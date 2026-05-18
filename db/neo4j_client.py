"""
Neo4j client provider for the CGT Multi-Agent Pipeline.
Includes fallback queue serialization if the Neo4j instance is unreachable.
"""

import os
import json
from dotenv import load_dotenv
from neo4j import GraphDatabase
from utils.logging_utils import get_logger
from config import settings

logger = get_logger(__name__)

# Ensure environment variables are loaded
load_dotenv()

class Neo4jClient:
    """
    Client for managing connections and Cypher queries on Neo4j AuraDB.
    Enforces a graceful fallback to a local JSON file queue if the database is unreachable.
    """
    def __init__(self):
        self.uri = os.getenv("NEO4J_URI")
        self.user = os.getenv("NEO4J_USER", "neo4j")  # Aura default is neo4j
        self.password = os.getenv("NEO4J_PASSWORD")
        self.driver = None
        self.available = False

    def connect(self) -> bool:
        """
        Attempts to connect to the Neo4j database.
        Sets self.available to True on success, or False with a warning on failure.
        """
        if not self.uri or not self.password:
            logger.warning(
                "Neo4j environment variables (NEO4J_URI, NEO4J_PASSWORD) are missing. "
                "Neo4jClient will operate in fallback mode."
            )
            self.available = False
            return False

        try:
            logger.info(f"Connecting to Neo4j at {self.uri} as {self.user}...")
            # We configure short connection timeouts to prevent the client hanging if Aura is offline
            self.driver = GraphDatabase.driver(
                self.uri,
                auth=(self.user, self.password),
                connection_timeout=5.0,
                max_connection_lifetime=600
            )
            # Verify connectivity
            self.available = self.ping()
            if self.available:
                logger.info("Neo4j database connection established successfully.")
            else:
                logger.warning("Neo4j ping failed. Operating in offline/fallback queue mode.")
            return self.available
        except Exception as e:
            logger.warning(
                f"Failed to connect to Neo4j database: {str(e)}. "
                f"All subsequent graph transactions will be queued in data/exports/."
            )
            self.driver = None
            self.available = False
            return False

    def ping(self) -> bool:
        """
        Pings the Neo4j server with a minimal query to verify the connection is alive.
        """
        if not self.driver:
            return False
        try:
            # Aura instances can go to sleep or take a moment to wake up, so we catch errors
            with self.driver.session() as session:
                result = session.run("RETURN 1 AS val")
                record = result.single()
                return record is not None and record["val"] == 1
        except Exception as e:
            logger.warning(f"Neo4j ping connection test failed: {str(e)}")
            return False

    def run_query(self, query: str, params: dict = None, run_id: str = "offline_run"):
        """
        Executes a Cypher query. If Neo4j is offline or unavailable,
        the query and params are serialized into a local JSON queue file.
        """
        if params is None:
            params = {}

        if self.available and self.driver:
            try:
                with self.driver.session() as session:
                    result = session.run(query, params)
                    # Convert to list of dicts for safety
                    return [record.data() for record in result]
            except Exception as e:
                logger.error(f"Neo4j query execution error: {str(e)}. Query: {query}")
                raise e
        else:
            # Unreachable/fallback mode: append to a local JSON file queue
            export_dir = getattr(settings, 'EXPORT_DIR', 'data/exports')
            os.makedirs(export_dir, exist_ok=True)
            queue_file_path = os.path.join(export_dir, f"neo4j_queue_{run_id}.json")
            
            queue_item = {
                "query": query,
                "params": params,
                "timestamp": datetime.now().isoformat() if 'datetime' in globals() else None
            }
            
            # Simple timestamp generation if datetime import is missing
            try:
                from datetime import datetime
                queue_item["timestamp"] = datetime.now().isoformat()
            except ImportError:
                pass

            logger.warning(f"Neo4j offline. Writing transaction query to offline queue: {queue_file_path}")
            
            existing_queue = []
            if os.path.exists(queue_file_path):
                try:
                    with open(queue_file_path, "r", encoding="utf-8") as f:
                        existing_queue = json.load(f)
                except Exception as ex:
                    logger.error(f"Failed to read existing offline Neo4j queue: {str(ex)}")

            existing_queue.append(queue_item)
            
            try:
                with open(queue_file_path, "w", encoding="utf-8") as f:
                    json.dump(existing_queue, f, indent=2, ensure_ascii=False)
            except Exception as ex:
                logger.error(f"Failed to write transaction queue to {queue_file_path}: {str(ex)}")
            
            return [{"status": "queued", "filepath": queue_file_path}]

    def close(self):
        """
        Closes the Neo4j driver connection session.
        """
        if self.driver:
            logger.info("Closing Neo4j client connection driver.")
            try:
                self.driver.close()
            except Exception as e:
                logger.error(f"Error while closing Neo4j driver: {str(e)}")
            self.driver = None
            self.available = False

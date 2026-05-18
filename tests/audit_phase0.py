"""
Audit script for Phase 0 Base Setup verification.
Validates connections to Supabase, Neo4j, Groq, and HuggingFace, and verifies the schema.
"""

import os
import sys
import json
from datetime import datetime

# Add root folder to sys.path so we can import from config, db, utils
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv
load_dotenv()

from utils.logging_utils import get_logger
from config import settings

logger = get_logger("audit_phase0")

def run_audit():
    logger.info("Starting Phase 0 Base Setup Connection & Schema Audit...")
    
    checks = {
        "supabase_connection": False,
        "neo4j_connection": False,
        "groq_api": False,
        "huggingface_token": False,
        "supabase_schema_tables": False,
        "supabase_pgvector": False
    }
    
    details = {}
    total_checks = 6

    # 1. HuggingFace Token Check
    logger.info("--- Check 1: HuggingFace Token ---")
    hf_token = os.getenv("HUGGINGFACE_TOKEN")
    if hf_token and hf_token.strip().startswith("hf_"):
        logger.info("[PASS] HUGGINGFACE_TOKEN is set and valid format.")
        checks["huggingface_token"] = True
        details["huggingface_token"] = "Token is present and starts with 'hf_'"
    else:
        logger.error("[FAIL] HUGGINGFACE_TOKEN is missing or malformed.")
        details["huggingface_token"] = "Token missing or doesn't start with 'hf_'"

    # 2. Supabase Connection Check
    logger.info("--- Check 2: Supabase Connection ---")
    try:
        from db.supabase_client import get_client
        supabase = get_client()
        # Connection test: read something from the DB
        # If pgvector extension is enabled, we should be able to run a query or check connection
        logger.info("Supabase client created. Verifying connection status...")
        # Since we use service_role, let's verify if we can make a query
        # We can query 'runs' or 'papers' table which are guaranteed to exist if schema is run
        response = supabase.table("runs").select("id").limit(1).execute()
        logger.info("[PASS] Connected to Supabase successfully.")
        checks["supabase_connection"] = True
        details["supabase_connection"] = "Successfully queried Supabase runs table."
    except Exception as e:
        logger.error(f"[FAIL] Supabase connection failed: {str(e)}")
        details["supabase_connection"] = f"Failed to connect or query: {str(e)}"

    # 3. Supabase Schema and Tables Check
    logger.info("--- Check 3: Supabase Schema Tables ---")
    required_tables = ["papers", "chunks", "codes", "groundedness_log", "clusters", "human_review_queue", "runs"]
    table_status = {}
    all_tables_exist = True
    
    if checks["supabase_connection"]:
        for table in required_tables:
            try:
                # Attempt to query the table
                supabase.table(table).select("*").limit(0).execute()
                table_status[table] = "EXISTS"
                logger.info(f"  Table '{table}': EXISTS")
            except Exception as e:
                table_status[table] = f"MISSING/ERROR: {str(e)}"
                logger.error(f"  Table '{table}': FAIL ({str(e)})")
                all_tables_exist = False
        
        if all_tables_exist:
            logger.info("[PASS] All required Supabase tables are present.")
            checks["supabase_schema_tables"] = True
            details["supabase_schema_tables"] = "All 7 required tables exist."
        else:
            logger.error("[FAIL] One or more required Supabase tables are missing. Have you run the schema.sql in Supabase SQL editor?")
            details["supabase_schema_tables"] = table_status
    else:
        logger.warning("[SKIP] Skipping table checks because Supabase connection failed.")
        details["supabase_schema_tables"] = "Skipped (No Supabase connection)"

    # 4. pgvector Extension Check
    logger.info("--- Check 4: pgvector Extension ---")
    if checks["supabase_connection"]:
        try:
            # If pgvector is enabled, chunks should have an embedding column of type vector(768)
            # We can verify by querying a dummy representation or schema properties if supported,
            # but since chunks table has embedding column, we can do a mock select containing the column
            supabase.table("chunks").select("embedding").limit(1).execute()
            logger.info("[PASS] pgvector extension appears to be active (chunks.embedding column is queryable).")
            checks["supabase_pgvector"] = True
            details["supabase_pgvector"] = "chunks.embedding column is queryable, meaning vector type is active."
        except Exception as e:
            logger.error(f"[FAIL] pgvector check failed. Embedding column is not queryable: {str(e)}")
            details["supabase_pgvector"] = f"Failed pgvector validation: {str(e)}"
    else:
        logger.warning("[SKIP] Skipping pgvector check because Supabase connection failed.")
        details["supabase_pgvector"] = "Skipped (No Supabase connection)"

    # 5. Neo4j Connection Check
    logger.info("--- Check 5: Neo4j AuraDB Connection ---")
    try:
        from db.neo4j_client import Neo4jClient
        neo4j_client = Neo4jClient()
        connected = neo4j_client.connect()
        if connected:
            logger.info("[PASS] Connected to Neo4j AuraDB instance successfully.")
            checks["neo4j_connection"] = True
            details["neo4j_connection"] = "Ping returned success."
            neo4j_client.close()
        else:
            logger.error("[FAIL] Neo4j is offline or connection failed. (Offline fallback queue mode will be active).")
            details["neo4j_connection"] = "Unreachable. Operating in offline/fallback mode."
    except Exception as e:
        logger.error(f"[FAIL] Neo4j connector raised error: {str(e)}")
        details["neo4j_connection"] = f"Failed with exception: {str(e)}"

    # 6. Groq API Check
    logger.info("--- Check 6: Groq API Connection ---")
    groq_key = os.getenv("GROQ_API_KEY")
    if not groq_key:
        logger.error("[FAIL] GROQ_API_KEY environment variable is missing.")
        details["groq_api"] = "Key missing in environment."
    else:
        try:
            from langchain_groq import ChatGroq
            # Minimal completion test call
            chat = ChatGroq(model="llama-3.3-70b-versatile", temperature=0.0, max_tokens=10)
            logger.info("Sending test message to Groq (Llama 3.3)...")
            response = chat.invoke("Say OK")
            result_text = response.content.strip()
            logger.info(f"Groq response: '{result_text}'")
            logger.info("[PASS] Groq API connection and chat response verified.")
            checks["groq_api"] = True
            details["groq_api"] = f"Success. Groq responded: '{result_text}'"
        except Exception as e:
            logger.error(f"[FAIL] Groq test call failed: {str(e)}")
            details["groq_api"] = f"Failed test call: {str(e)}"

    # Summary
    passed_checks = sum(1 for v in checks.values() if v is True)
    logger.info("========================================")
    logger.info(f"Phase 0 Audit: {passed_checks}/{total_checks} checks passed.")
    logger.info("========================================")

    # Save to export folder
    export_dir = getattr(settings, 'EXPORT_DIR', 'data/exports')
    os.makedirs(export_dir, exist_ok=True)
    report_path = os.path.join(export_dir, "audit_phase0.json")
    
    report_data = {
        "timestamp": datetime.now().isoformat(),
        "passed_checks": passed_checks,
        "total_checks": total_checks,
        "success": passed_checks >= 5, # Groq and/or Neo4j offline fallbacks are allowed to fail if needed but should pass for full run
        "checks": checks,
        "details": details
    }
    
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False)
        
    logger.info(f"Audit report saved to: {report_path}")
    
    return report_data

if __name__ == "__main__":
    result = run_audit()
    sys.exit(0 if result["passed_checks"] >= 5 else 1)

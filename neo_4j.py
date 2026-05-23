import json
import os
from db.neo4j_client import Neo4jClient

run_id = "cgt_2_20260523_153111"
queue_file = f"data/exports/neo4j_queue_{run_id}.json"

if os.path.exists(queue_file):
    with open(queue_file, "r", encoding="utf-8") as f:
        queue = json.load(f)
    
    client = Neo4jClient()
    if client.connect():
        print(f"Syncing {len(queue)} queries to Neo4j for run {run_id}...")
        with client.driver.session() as session:
            for idx, item in enumerate(queue):
                session.run(item["query"], item["params"])
        print("Sync complete!")
        client.close()
    else:
        print("Neo4j database is still offline. Please check your connection settings in .env.")
else:
    print(f"Queue file {queue_file} not found.")

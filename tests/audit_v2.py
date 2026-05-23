"""
audit_v2.py — Standalone audit script that verifies the v2 environment before any phase begins.
"""

import os
import sys
import pathlib

# Set paths so we can import from root
sys.path.append(str(pathlib.Path(__file__).parent.parent.absolute()))

from dotenv import load_dotenv
load_dotenv()

def print_result(check_name, status, details=""):
    color = "\033[92mPASS\033[0m" if status else "\033[91mFAIL\033[0m"
    detail_str = f" ({details})" if details else ""
    print(f"[{color}] {check_name}{detail_str}")

def main():
    print("========================================")
    print("RUNNING V2 BASE SETUP AUDIT")
    print("========================================\n")
    
    passed_checks = 0
    total_checks = 7

    # Check 1: All new requirements.txt packages import correctly
    print("Check 1: Importing V2 packages...")
    packages = ["faiss", "bertopic", "keybert", "scipy", "rich", "spacy"]
    pkg_status = {}
    all_pkg_ok = True
    for pkg in packages:
        try:
            __import__(pkg)
            pkg_status[pkg] = True
        except ImportError as e:
            pkg_status[pkg] = False
            all_pkg_ok = False
            print(f"  Failed to import {pkg}: {e}")
    
    print_result("V2 Imports", all_pkg_ok, ", ".join([f"{k}: {'OK' if v else 'MISSING'}" for k, v in pkg_status.items()]))
    if all_pkg_ok:
        passed_checks += 1

    # Check 2: spaCy model en_core_web_sm is loadable
    print("\nCheck 2: Loading spaCy model...")
    spacy_ok = False
    spacy_details = "Not attempted because spacy import failed"
    if pkg_status.get("spacy", False):
        try:
            import spacy
            spacy.load("en_core_web_sm")
            spacy_ok = True
            spacy_details = "en_core_web_sm loaded successfully"
        except Exception as e:
            spacy_details = str(e)
    print_result("spaCy Model", spacy_ok, spacy_details)
    if spacy_ok:
        passed_checks += 1

    # Check 3 & 4: Database Connection, Tables, and Columns
    # Let's initialize the Supabase client
    db_conn_ok = False
    tables_ok = False
    cols_ok = False
    db_details = ""
    
    try:
        from db.supabase_client import get_client
        client = get_client()
        db_conn_ok = True
    except Exception as e:
        db_details = f"Supabase client initialization failed: {e}"

    if db_conn_ok:
        print("\nCheck 3: Verifying new Supabase columns...")
        # Check papers columns
        columns_to_check = {
            "papers": ["specter2_relevance_score", "relevance_flagged", "fulltext_source", "unpaywall_oa_url", "fulltext_retrieval_attempted"],
            "codes": ["semantic_support_score", "entailment_score", "contradiction_score", "groundedness_score", "epistemic_status", "candidate_codes", "coding_method", "groundedness_version", "updated_at"],
            "clusters": ["epistemic_distribution", "bertopic_top_words", "is_tension_cluster", "updated_at"],
            "isr_genai_log": ["reasoning_role"]
        }
        
        cols_ok = True
        col_details = []
        for table, cols in columns_to_check.items():
            try:
                # Select only the specific columns with limit 0 to see if it succeeds
                col_select = ",".join(cols)
                client.table(table).select(col_select).limit(0).execute()
                col_details.append(f"{table}: OK")
            except Exception as e:
                cols_ok = False
                col_details.append(f"{table}: FAILED ({str(e)[:60]}...)")
        
        print_result("Supabase Columns", cols_ok, ", ".join(col_details))
        if cols_ok:
            passed_checks += 1
            
        print("\nCheck 4: Verifying new Supabase tables...")
        new_tables = ["query_expansions", "salience_scores", "isr_genai_log"]
        tables_ok = True
        tab_details = []
        for tab in new_tables:
            try:
                client.table(tab).select("*").limit(0).execute()
                tab_details.append(f"{tab}: OK")
            except Exception as e:
                tables_ok = False
                tab_details.append(f"{tab}: FAILED ({str(e)[:60]}...)")
                
        print_result("Supabase Tables", tables_ok, ", ".join(tab_details))
        if tables_ok:
            passed_checks += 1
    else:
        print_result("Supabase Columns", False, db_details)
        print_result("Supabase Tables", False, db_details)

    # Check 5: UNPAYWALL_EMAIL is set in environment and non-empty
    print("\nCheck 5: Verifying UNPAYWALL_EMAIL...")
    unpaywall_email = os.getenv("UNPAYWALL_EMAIL")
    unpaywall_ok = bool(unpaywall_email and unpaywall_email.strip())
    print_result("UNPAYWALL_EMAIL", unpaywall_ok, f"Value: {unpaywall_email}" if unpaywall_ok else "Missing or empty")
    if unpaywall_ok:
        passed_checks += 1

    # Check 6: outputs/ directory exists and is writable
    print("\nCheck 6: Verifying outputs/ directory...")
    outputs_dir = pathlib.Path("outputs")
    outputs_ok = False
    outputs_details = ""
    if outputs_dir.exists() and outputs_dir.is_dir():
        # Try to write a dummy file
        try:
            dummy_file = outputs_dir / ".dummy_audit_write"
            dummy_file.write_text("test")
            dummy_file.unlink()
            outputs_ok = True
            outputs_details = "Directory exists and is writable"
        except Exception as e:
            outputs_details = f"Not writable: {e}"
    else:
        outputs_details = "Directory does not exist"
        
    print_result("Outputs Directory", outputs_ok, outputs_details)
    if outputs_ok:
        passed_checks += 1

    # Check 7: db_wipe.py runs without error on a dummy run_id
    print("\nCheck 7: Testing db_wipe.py...")
    wipe_ok = False
    wipe_details = ""
    try:
        from utils.db_wipe import wipe_run
        wipe_run("dummy_audit_run_id_12345")
        wipe_ok = True
        wipe_details = "wipe_run executed without exception"
    except Exception as e:
        wipe_details = str(e)
        
    print_result("DB Wipe Utility", wipe_ok, wipe_details)
    if wipe_ok:
        passed_checks += 1

    print("\n========================================")
    print(f"V2 Base Setup Audit: {passed_checks}/{total_checks} checks passed")
    print("========================================")
    
    if passed_checks == total_checks:
        print("\033[92mALL AUDIT CHECKS PASSED! READY FOR PHASE 1.\033[0m")
        sys.exit(0)
    else:
        print("\033[91mSOME AUDIT CHECKS FAILED. Please resolve issues before proceeding.\033[0m")
        sys.exit(1)

if __name__ == "__main__":
    main()

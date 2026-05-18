"""
Utility script to inspect the generated categories (clusters) and qualitative codes for a specific pipeline run in Supabase.
"""

import os
import sys
import json
import argparse
from datetime import datetime
from dotenv import load_dotenv

# Ensure environment variables are loaded
load_dotenv()

# Reconfigure standard streams to UTF-8 to prevent Windows CMD/PowerShell character map encoding crashes
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

from db.supabase_client import get_client

def inspect_run(run_id: str = None):
    supabase = get_client()

    # 1. Fetch available runs if no run_id is supplied
    if not run_id:
        print("Fetching runs from Supabase...")
        try:
            runs_resp = supabase.table("runs").select("*").order("created_at", desc=True).limit(10).execute()
            runs = runs_resp.data
        except Exception as e:
            print(f"Error fetching runs: {str(e)}")
            sys.exit(1)

        if not runs:
            print("No runs found in the database. Run the pipeline first!")
            return

        print("\n--- RECENT PIPELINE RUNS ---")
        for i, run in enumerate(runs):
            print(f"[{i+1}] Run ID: {run['id']}")
            print(f"    Query: '{run['query']}' | Tag: '{run['query_tag']}'")
            print(f"    Status: {run['status']} | Created: {run['created_at']}")
            print(f"    Papers: {run['paper_count']} | Chunks: {run['chunk_count']} | Codes: {run['code_count']} | Clusters: {run['cluster_count']}\n")

        choice = input("Select a run index to inspect (default 1): ").strip()
        if not choice:
            idx = 0
        else:
            try:
                idx = int(choice) - 1
                if idx < 0 or idx >= len(runs):
                    raise ValueError()
            except ValueError:
                print("Invalid selection. Defaulting to the latest run [1].")
                idx = 0
        
        run_id = runs[idx]["id"]

    print(f"\n=======================================================")
    print(f"INSPECTING PIPELINE RUN: {run_id}")
    print(f"=======================================================")

    # 2. Fetch specific run details
    try:
        run_resp = supabase.table("runs").select("*").eq("id", run_id).execute()
        if not run_resp.data:
            print(f"Run ID '{run_id}' not found in 'runs' table.")
            sys.exit(1)
        run_details = run_resp.data[0]
    except Exception as e:
        print(f"Error fetching run details: {str(e)}")
        sys.exit(1)

    print(f"Query:              '{run_details['query']}'")
    print(f"Query Tag:          '{run_details['query_tag']}'")
    print(f"Status:              {run_details['status']}")
    print(f"Papers Ingested:     {run_details['paper_count']}")
    print(f"Chunks Ingested:     {run_details['chunk_count']}")
    print(f"Codes Generated:     {run_details['code_count']}")
    print(f"Verified Codes:      {run_details['verified_code_count']}")
    print(f"Clusters:            {run_details['cluster_count']}")
    print(f"Noise Codes:         {run_details['noise_code_count']}")
    print(f"Created At:          {run_details['created_at']}")
    print(f"Completed At:        {run_details['completed_at']}")
    print(f"-------------------------------------------------------\n")

    # 3. Fetch Clusters for the run
    try:
        clusters_resp = supabase.table("clusters").select("*").eq("run_id", run_id).order("cluster_index").execute()
        clusters = clusters_resp.data
    except Exception as e:
        print(f"Error fetching clusters: {str(e)}")
        sys.exit(1)

    if not clusters:
        print(f"No categories/clusters found for run '{run_id}'.")
        return

    # 4. Fetch Codes for the run to map them
    try:
        codes_resp = supabase.table("codes").select("*").eq("run_id", run_id).execute()
        all_codes = codes_resp.data
    except Exception as e:
        print(f"Error fetching codes: {str(e)}")
        sys.exit(1)

    # 5. Fetch Papers to resolve titles
    try:
        papers_resp = supabase.table("papers").select("id, title").eq("run_id", run_id).execute()
        papers_map = {p["id"]: p["title"] for p in papers_resp.data}
    except Exception as e:
        papers_map = {}

    # Map codes by cluster_id
    cluster_codes_map = {}
    noise_codes = []
    for c in all_codes:
        cid = c.get("cluster_id")
        if cid:
            if cid not in cluster_codes_map:
                cluster_codes_map[cid] = []
            cluster_codes_map[cid].append(c)
        else:
            noise_codes.append(c)

    # 6. Build Console Output and Markdown Report
    markdown_lines = []
    markdown_lines.append(f"# Qualitative Synthesis Report")
    markdown_lines.append(f"**Run ID:** `{run_id}`  ")
    markdown_lines.append(f"**Research Query:** *\"{run_details['query']}\"*  ")
    markdown_lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  ")
    markdown_lines.append(f"\n---\n")

    print(f"Found {len(clusters)} synthesized categories/clusters:")
    
    for c_idx, cluster in enumerate(clusters):
        cid = cluster["id"]
        is_noise = cluster.get("is_noise", False)
        
        lbl = cluster.get("cluster_label", "Unnamed Category")
        rep_code = cluster.get("representative_code", "N/A")
        themes = cluster.get("key_themes") or []
        themes_str = ", ".join(themes) if themes else "None"
        coherence = cluster.get("coherence_score")
        coherence_str = f"{coherence:.4f}" if coherence is not None else "N/A"
        
        # Get codes inside cluster
        members = cluster_codes_map.get(cid, [])
        
        header = f"Category #{cluster.get('cluster_index', c_idx+1)}: {lbl}"
        print(f"\n=======================================================")
        print(f"[*] {header}")
        print(f"=======================================================")
        print(f"  Coherence Score:      {coherence_str}")
        print(f"  Representative Code:  '{rep_code}'")
        print(f"  Key Themes:           {themes_str}")
        print(f"  Member Codes Count:   {len(members)}")
        
        memo = cluster.get("memo")
        if memo:
            if isinstance(memo, str):
                try:
                    memo = json.loads(memo)
                except:
                    pass
            if isinstance(memo, dict):
                print(f"\n  MEMO SUMMARY:")
                print(f"    - Core Phenomenon:   {memo.get('core_phenomenon', 'N/A')}")
                print(f"    - Conceptual Definition: {memo.get('conceptual_definition', 'N/A')}")
                print(f"    - Theoretical Integration: {memo.get('theoretical_integration', 'N/A')[:200]}...")
        
        markdown_lines.append(f"## {header}")
        markdown_lines.append(f"- **Representative Code:** '{rep_code}'")
        markdown_lines.append(f"- **Key Themes:** {themes_str}")
        markdown_lines.append(f"- **Coherence:** {coherence_str}")
        markdown_lines.append(f"- **Member Codes count:** {len(members)}")
        
        if memo and isinstance(memo, dict):
            markdown_lines.append(f"\n### Memo")
            markdown_lines.append(f"**Core Phenomenon:** {memo.get('core_phenomenon', 'N/A')}  ")
            markdown_lines.append(f"**Conceptual Definition:** {memo.get('conceptual_definition', 'N/A')}  ")
            markdown_lines.append(f"**Theoretical Integration:** {memo.get('theoretical_integration', 'N/A')}  ")
            
        print(f"\n  MEMBER CODES & GROUNDED QUOTES:")
        if not members:
            print("    (No member codes matched)")
            markdown_lines.append("\n*(No member codes matched)*\n")
        else:
            markdown_lines.append(f"\n### Grounded Codes ({len(members)})")
            markdown_lines.append("| Grounded Code | Verbatim Quote Support | Source Paper |")
            markdown_lines.append("|---|---|---|")
            
            for m_idx, member in enumerate(members):
                code_text = member.get("code")
                quote = member.get("verbatim_quote") or ""
                quote_clean = quote.replace("\n", " ").strip()
                status = member.get("groundedness_status", "pending")
                paper_id = member.get("paper_id")
                paper_title = papers_map.get(paper_id, "Unknown Paper")
                
                print(f"    {m_idx+1}. [{status.upper()}] '{code_text}'")
                if quote_clean:
                    print(f"       Quote: \"{quote_clean[:120]}...\"")
                print(f"       Paper:  {paper_title}\n")
                
                markdown_lines.append(f"| **'{code_text}'** | *\"{quote_clean}\"* | {paper_title} |")
                
        markdown_lines.append(f"\n---\n")

    # Add Noise Codes
    if noise_codes:
        print(f"\n=======================================================")
        print(f"[*] Unclustered (Noise) Codes")
        print(f"=======================================================")
        print(f"  Count: {len(noise_codes)}")
        
        markdown_lines.append(f"## Unclustered (Noise) Codes")
        markdown_lines.append(f"**Count:** {len(noise_codes)} unclustered codes  \n")
        markdown_lines.append("| Code | Support Quote | Paper |")
        markdown_lines.append("|---|---|---|")
        
        for n_idx, nc in enumerate(noise_codes):
            code_text = nc.get("code")
            quote = nc.get("verbatim_quote") or ""
            quote_clean = quote.replace("\n", " ").strip()
            paper_id = nc.get("paper_id")
            paper_title = papers_map.get(paper_id, "Unknown Paper")
            
            print(f"    {n_idx+1}. '{code_text}' | Paper: {paper_title}")
            markdown_lines.append(f"| **'{code_text}'** | *\"{quote_clean}\"* | {paper_title} |")
            
        markdown_lines.append(f"\n---\n")

    # Write report file
    os.makedirs("data/exports", exist_ok=True)
    report_path = f"data/exports/cluster_report_{run_id}.md"
    try:
        with open(report_path, "w", encoding="utf-8") as f:
            f.write("\n".join(markdown_lines))
        print(f"\nDetailed Qualitative Synthesis Report successfully generated at:")
        print(f" {os.path.abspath(report_path)}")
    except Exception as e:
        print(f"Failed to save Markdown report: {str(e)}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inspect Supabase categories/clusters for a CGT pipeline run.")
    parser.add_argument("--run-id", type=str, default=None, help="The Supabase run_id to inspect.")
    args = parser.parse_args()
    
    inspect_run(args.run_id)

"""
Human-in-the-loop CLI interface for CGT Multi-Agent Pipeline.
Provides console-based review panels for the researcher to inspect and adjudicate corpus, codes, and clusters.
"""

import os
import json
import sys
from datetime import datetime
from typing import List, Dict, Tuple

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from db.supabase_client import get_client
from utils.logging_utils import get_logger

logger = get_logger(__name__)
console = Console()

def log_human_decision(run_id: str, action: str, details: dict):
    """Log human adjudication details to a local JSON file in outputs/."""
    log_dir = os.path.join("outputs", run_id, "isr_appendix")
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, "human_decisions_log.json")
    
    entry = {
        "timestamp": datetime.now().isoformat(),
        "run_id": run_id,
        "action": action,
        "details": details
    }
    
    decisions = []
    if os.path.exists(log_path):
        try:
            with open(log_path, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if content:
                    decisions = json.loads(content)
                    if not isinstance(decisions, list):
                        decisions = [decisions]
        except Exception:
            pass
            
    decisions.append(entry)
    
    try:
        with open(log_path, "w", encoding="utf-8") as f:
            json.dump(decisions, f, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.warning(f"Could not write human decision log: {e}")

def write_to_supabase_review_queue(run_id: str, paper_id: str, title: str, status: str):
    """Log individual paper acceptance/exclusion to Supabase human_review_queue."""
    client = get_client()
    try:
        client.table("human_review_queue").insert({
            "item_type": "paper",
            "item_id": paper_id,
            "reason": f"Corpus Adjudication (HI-1)",
            "context": {"title": title},
            "status": status,
            "run_id": run_id
        }).execute()
    except Exception as e:
        logger.warning(f"Could not write to human_review_queue table: {e}")

def show_corpus_summary(
    papers: List[Dict],
    run_id: str,
    query: str,
    auto_accept: bool = False
) -> Tuple[List[Dict], str, str]:
    """
    Displays a formatted rich table of fetched papers to the researcher.
    Allows researcher to accept all, exclude specific papers, re-run query, or quit.
    Returns: (filtered_papers, action_label, new_query_if_rerun)
    """
    if not papers:
        console.print("[yellow]Warning: No papers fetched to review.[/yellow]")
        return [], "accept", ""

    if auto_accept:
        logger.info("Auto-accepting corpus summary (non-interactive mode).")
        log_human_decision(run_id, "auto_accept", {"paper_count": len(papers), "query": query})
        for p in papers:
            write_to_supabase_review_queue(run_id, p.get("openalex_id", ""), p.get("title", ""), "accepted")
        return papers, "accept", ""

    if hasattr(sys.stdout, 'reconfigure'):
        try: sys.stdout.reconfigure(encoding='utf-8')
        except Exception: pass

    # Header Panel
    header = Panel(
        f"[bold cyan]Total Papers Fetched: {len(papers)}[/bold cyan]\n"
        f"[dim]Active Query: {query}[/dim]",
        title="[bold green]📋 H.O.T.L. INTERVENTION POINT 1: CORPUS REVIEW PANEL[/bold green]",
        border_style="cyan"
    )
    console.print(header)

    # Papers Table
    table = Table(show_header=True, header_style="bold blue")
    table.add_column("#", style="bold yellow", width=5)
    table.add_column("Status / Score", width=16)
    table.add_column("Title (truncated)", width=50)
    table.add_column("Year", style="bold cyan", width=6)
    table.add_column("Citations", style="bold magenta", width=10)
    table.add_column("Fulltext Source", width=16)


    for idx, paper in enumerate(papers, start=1):
        title = paper.get("title") or "Untitled"
        if len(title) > 47:
            title = title[:44] + "..."
            
        year = str(paper.get("year", "N/A"))
        citations = str(paper.get("citation_count", 0))
        ft_source = paper.get("fulltext_source") or paper.get("fulltext_status") or "abstract_only"
        
        score = paper.get("specter2_relevance_score", 1.0)
        flagged = paper.get("relevance_flagged", False)
        
        if flagged:
            status_str = f"[bold red]⚠ FLAGGED ({score:.2f})[/bold red]"
        else:
            status_str = f"[green]OK ({score:.2f})[/green]"

        table.add_row(
            str(idx),
            status_str,
            title,
            year,
            citations,
            ft_source
        )

    console.print(table)

    console.print("[bold cyan]Options:[/bold cyan]")
    console.print("  [bold green][a][/bold green] Accept all and continue")
    console.print("  [bold green][e][/bold green] Exclude specific papers (e.g. type 'e 2, 5, 8')")
    console.print("  [bold green][r][/bold green] Re-run with different query")
    console.print("  [bold green][q][/bold green] Quit")
    console.print("")

    try:
        user_input = input("Adjudication Choice: ").strip().lower()
    except (KeyboardInterrupt, EOFError):
        console.print("\n[yellow]Exiting review. Proceeding with all papers by default.[/yellow]")
        user_input = "a"

    if not user_input or user_input == "a":
        log_human_decision(run_id, "accept_all", {"paper_count": len(papers)})
        for p in papers:
            write_to_supabase_review_queue(run_id, p.get("openalex_id", ""), p.get("title", ""), "accepted")
        return papers, "accept", ""

    elif user_input == "q":
        log_human_decision(run_id, "quit", {})
        return [], "quit", ""

    elif user_input == "r":
        try:
            new_query = input("Enter new search query: ").strip()
        except (KeyboardInterrupt, EOFError):
            new_query = query
        log_human_decision(run_id, "rerun", {"new_query": new_query})
        return [], "rerun", new_query

    elif user_input.startswith("e") or "," in user_input or user_input.isdigit():
        clean_input = user_input[1:].strip() if user_input.startswith("e") else user_input
        
        excluded_indices = set()
        parts = clean_input.split(",")
        for part in parts:
            try:
                val = int(part.strip())
                if 1 <= val <= len(papers):
                    excluded_indices.add(val - 1)
                else:
                    console.print(f"[yellow]Warning: Index '{val}' out of bounds (1-{len(papers)}).[/yellow]")
            except ValueError:
                pass

        if not excluded_indices:
            console.print("[yellow]No valid exclusions entered. Proceeding with full corpus.[/yellow]")
            log_human_decision(run_id, "accept_all", {"paper_count": len(papers)})
            for p in papers:
                write_to_supabase_review_queue(run_id, p.get("openalex_id", ""), p.get("title", ""), "accepted")
            return papers, "accept", ""

        filtered_papers = []
        exclusions_logged = []
        for idx, paper in enumerate(papers):
            title = paper.get("title") or "Untitled"
            openalex_id = paper.get("openalex_id", "")
            if idx in excluded_indices:
                console.print(f"[bold red]❌ EXCLUDED:[/bold red] {title}")
                write_to_supabase_review_queue(run_id, openalex_id, title, "excluded")
                exclusions_logged.append({"openalex_id": openalex_id, "title": title})
            else:
                filtered_papers.append(paper)
                write_to_supabase_review_queue(run_id, openalex_id, title, "accepted")

        log_human_decision(run_id, "exclude", {"excluded_papers": exclusions_logged, "remaining_count": len(filtered_papers)})
        console.print(f"[green]Remaining Papers: {len(filtered_papers)}[/green]\n")
        return filtered_papers, "accept", ""

    else:
        log_human_decision(run_id, "accept_all", {"paper_count": len(papers)})
        for p in papers:
            write_to_supabase_review_queue(run_id, p.get("openalex_id", ""), p.get("title", ""), "accepted")
        return papers, "accept", ""

def show_contested_review(
    contested_codes: List[Dict],
    run_id: str,
    auto_accept: bool = False
) -> List[Dict]:
    """
    Displays contested qualitative codes to the researcher for adjudication.
    Options per code: [a] accept as-is, [u] upgrade to verified, [r] reject, [s] skip.
    Writes decisions to local decisions log and updates Supabase.
    """
    if not contested_codes:
        console.print("[green]No contested codes found to review. All codes are grounded or resolved.[/green]")
        return []

    if auto_accept:
        logger.info("Auto-accepting all contested codes (non-interactive mode).")
        log_human_decision(run_id, "auto_accept_contested", {"contested_count": len(contested_codes)})
        client = get_client()
        for c in contested_codes:
            try:
                client.table("codes").update({"groundedness_status": "verified"}).eq("id", c["id"]).execute()
                c["groundedness_status"] = "verified"
            except Exception as e:
                logger.warning(f"Failed to auto-accept code: {e}")
        return contested_codes

    console.print(Panel(
        f"[bold yellow]Total Contested Codes to Review: {len(contested_codes)}[/bold yellow]\n"
        f"Reviewing semantic, entailment, and contradiction tensions...",
        title="[bold yellow]🔍 H.O.T.L. INTERVENTION POINT 2: CONTESTED QUALITATIVE CODES REVIEW[/bold yellow]",
        border_style="yellow"
    ))

    client = get_client()
    for idx, c in enumerate(contested_codes, start=1):
        code_text = c.get("code") or "Untitled Code"
        cluster_id = c.get("cluster_id") or "N/A"
        
        S = c.get("semantic_support_score", 0.0)
        E = c.get("entailment_score", 0.0)
        C = c.get("contradiction_score", 0.0)
        G = c.get("groundedness_score", 0.0)
        
        source = c.get("source_text") or c.get("verbatim_quote") or "N/A"
        contest = c.get("contesting_passage") or "N/A"
        
        card = Panel(
            f"[bold cyan]Code:[/bold cyan] {code_text}\n"
            f"[bold dim]Cluster ID:[/bold dim] {cluster_id}\n"
            f"[bold dim]Scores:[/bold dim] G={G:.3f} | S={S:.3f} | E={E:.3f} | C={C:.3f}\n\n"
            f"[bold green]Supporting Passage (Premise):[/bold green]\n{source}\n\n"
            f"[bold red]Contesting Passage (Potential Contradiction):[/bold red]\n{contest}",
            title=f"[bold yellow]Contested Code {idx}/{len(contested_codes)}[/bold yellow]",
            border_style="yellow"
        )
        console.print(card)
        
        console.print("[bold cyan]Options:[/bold cyan]")
        console.print("  [bold green][a][/bold green] Accept as-is (mark as verified)")
        console.print("  [bold green][u][/bold green] Upgrade to verified (mark verified with reasoning explanation)")
        console.print("  [bold green][r][/bold green] Reject code")
        console.print("  [bold green][s][/bold green] Skip (keep pending)")
        console.print("")
        
        try:
            choice = input("Adjudication Choice: ").strip().lower()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[yellow]Skipping remaining contested codes.[/yellow]")
            break
            
        if choice == "a":
            status = "verified"
            reason = "Accepted as-is by researcher."
        elif choice == "u":
            status = "verified"
            try:
                reason = input("Enter upgrade rationale/reasoning: ").strip()
            except (KeyboardInterrupt, EOFError):
                reason = "Upgraded to verified with general research endorsement."
            if not reason:
                reason = "Upgraded to verified with general research endorsement."
        elif choice == "r":
            status = "rejected"
            reason = "Rejected due to ungrounded or contradicted evidence."
        else:
            status = "pending"
            reason = "Skipped review, kept pending."
            
        c["groundedness_status"] = status
        
        try:
            client.table("codes").update({
                "groundedness_status": status,
                "reasoning": f"{c.get('reasoning') or ''} [Researcher Adjudication: {reason}]"
            }).eq("id", c["id"]).execute()
        except Exception as e:
            logger.warning(f"Could not update adjudicated status in Supabase: {e}")
            
        log_human_decision(run_id, "adjudicate_contested_code", {
            "code_id": c["id"],
            "code": code_text,
            "status_assigned": status,
            "rationale": reason
        })
        
        console.print(f"[green]Decision recorded: {status.upper()}[/green]\n")
        
    return contested_codes


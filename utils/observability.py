"""
observability.py — Stage complete rich output panels and JSON logging.
"""

import os
import sys
import json
from datetime import datetime
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

# Reconfigure streams to UTF-8 to prevent Windows CMD/PowerShell encoding crashes
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
if hasattr(sys.stderr, 'reconfigure'):
    try:
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

console = Console()

def pipeline_header(run_id: str, query: str, stages: list[str]):
    """Prints the pipeline start header with stage list using rich."""
    table = Table(show_header=True, header_style="bold blue", box=None)
    table.add_column("Seq", style="dim", width=4)
    table.add_column("Stage Name", style="cyan")
    
    for idx, stage in enumerate(stages, 1):
        table.add_row(str(idx), stage)
        
    panel = Panel(
        table,
        title=f"[bold green]CGT Pipeline Started — Run ID: {run_id}[/bold green]",
        subtitle=f"[dim]Query: {query}[/dim]"
    )
    console.print(panel)

def stage_complete(stage_name: str, metrics: dict, run_id: str, elapsed_s: float):
    """
    Prints a formatted stage summary using rich.Panel.
    Writes metrics as JSON to outputs/{run_id}/logs/pipeline_{run_id}.log
    """
    table = Table(show_header=False, box=None)
    table.add_column("Metric", style="bold cyan")
    table.add_column("Value", style="green")
    
    for key, val in metrics.items():
        table.add_row(str(key), str(val))
    
    # Use ASCII checkmark as a safe fallback if encoding issues persist
    checkmark = "✓" if sys.stdout.encoding and sys.stdout.encoding.lower() == 'utf-8' else "[OK]"
    panel = Panel(
        table,
        title=f"[bold green]{checkmark} {stage_name}[/bold green]",
        subtitle=f"[dim]Elapsed: {elapsed_s:.2f}s[/dim]"
    )
    console.print(panel)
    
    # Write stage summary as JSON to outputs/{run_id}/logs/pipeline_{run_id}.log
    log_dir = os.path.join("outputs", run_id, "logs")
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, f"pipeline_{run_id}.log")
    
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "stage": stage_name,
        "elapsed_seconds": elapsed_s,
        "metrics": metrics
    }
    
    try:
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry) + "\n")
    except Exception as e:
        console.print(f"[bold yellow]Warning:[/bold yellow] Could not write stage complete metrics to {log_file}: {e}")

def warn_low_clusters(n_clusters: int, run_id: str):
    """Print a visible warning when cluster count is below MIN_CLUSTER_COUNT."""
    from rich.panel import Panel
    from rich.console import Console
    Console().print(Panel(
        f"[bold yellow]⚠ LOW CLUSTER WARNING[/bold yellow]\n"
        f"BERTopic produced only {n_clusters} cluster(s) after salience relaxation.\n"
        f"Analysis may lack structural depth. Consider expanding corpus or adjusting query.",
        border_style="yellow"
    ))
    
    # Write to pipeline log file
    log_dir = os.path.join("outputs", run_id, "logs")
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, f"pipeline_{run_id}.log")
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "stage": "Pipeline Warning",
        "warning": "LOW CLUSTER WARNING",
        "clusters_found": n_clusters,
        "message": f"BERTopic produced only {n_clusters} cluster(s) after salience relaxation."
    }
    try:
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry) + "\n")
    except Exception:
        pass

"""
cleanup_fulltext.py — Utility script to wipe downloaded full-text PDF files.
"""

import os
import sys
import shutil

# Try to import rich for premium visual aesthetics
try:
    from rich.console import Console
    from rich.prompt import Confirm
    from rich.table import Table
    from rich.panel import Panel
    HAS_RICH = True
    console = Console()
except ImportError:
    HAS_RICH = False

# Try to import settings from the framework config
try:
    from config import settings
    FULLTEXT_DIR = getattr(settings, 'FULLTEXT_DIR', 'data/fulltext')
except ImportError:
    # Fallback if imported outside workspace context
    FULLTEXT_DIR = 'data/fulltext'


def print_banner():
    title = "CGT Multi-Agent Framework — Full-Text PDF Cleanup Tool"
    if HAS_RICH:
        console.print(Panel.fit(
            f"[bold red]{title}[/bold red]\n"
            f"[dim]Locates and deletes cached academic PDFs to free up disk space or reset runs.[/dim]",
            border_style="red"
        ))
    else:
        print("=" * 60)
        print(title)
        print("Locates and deletes cached academic PDFs to free up disk space or reset runs.")
        print("=" * 60)


def format_size(bytes_size):
    """Format bytes into human-readable size."""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_size < 1024.0:
            return f"{bytes_size:.2f} {unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.2f} TB"


def main():
    print_banner()

    # Resolve absolute path for safety and clarity
    abs_path = os.path.abspath(FULLTEXT_DIR)
    
    if HAS_RICH:
        console.print(f"\n[bold cyan]Target Folder:[/bold cyan] [underline]{abs_path}[/underline]\n")
    else:
        print(f"\nTarget Folder: {abs_path}\n")

    # Check if folder exists
    if not os.path.exists(abs_path):
        if HAS_RICH:
            console.print(f"[yellow]! Directory does not exist:[/yellow] {abs_path}")
            if Confirm.ask("Would you like to create this directory now?"):
                os.makedirs(abs_path, exist_ok=True)
                console.print(f"[green]Directory created successfully.[/green]")
            return
        else:
            print(f"! Directory does not exist: {abs_path}")
            answer = input("Would you like to create this directory now? (y/n): ").strip().lower()
            if answer in ['y', 'yes']:
                os.makedirs(abs_path, exist_ok=True)
                print("Directory created successfully.")
            return

    # Scan the directory
    all_items = os.listdir(abs_path)
    if not all_items:
        if HAS_RICH:
            console.print("[green]The folder is already completely empty! No files to cleanup.[/green]")
        else:
            print("The folder is already completely empty! No files to cleanup.")
        return

    # Classify files
    pdf_files = []
    other_files = []
    total_size = 0

    for item in all_items:
        item_path = os.path.join(abs_path, item)
        if os.path.isfile(item_path):
            file_size = os.path.getsize(item_path)
            total_size += file_size
            if item.lower().endswith('.pdf'):
                pdf_files.append((item, file_size))
            else:
                other_files.append((item, file_size))

    # Display files found
    if HAS_RICH:
        table = Table(title="Cached Files Found", title_justify="left", show_header=True, header_style="bold magenta")
        table.add_column("Filename", style="cyan")
        table.add_column("Type", style="green")
        table.add_column("Size", style="yellow", justify="right")

        for name, size in pdf_files:
            table.add_row(name, "PDF Document", format_size(size))
        for name, size in other_files:
            table.add_row(name, "Other File", format_size(size))

        console.print(table)
        console.print(f"\n[bold]Summary:[/bold] Found [bold red]{len(pdf_files)} PDFs[/bold red] and [bold yellow]{len(other_files)} other files[/bold yellow] (Total: [bold green]{format_size(total_size)}[/bold green]).\n")
    else:
        print("Cached Files Found:")
        print("-" * 50)
        for name, size in pdf_files:
            print(f"{name:<35} | PDF | {format_size(size)}")
        for name, size in other_files:
            print(f"{name:<35} | Other | {format_size(size)}")
        print("-" * 50)
        print(f"Summary: Found {len(pdf_files)} PDFs and {len(other_files)} other files (Total: {format_size(total_size)}).\n")

    # Ask for confirmation
    confirmed = False
    if HAS_RICH:
        confirmed = Confirm.ask("[bold red]WARNING: Are you sure you want to permanently delete all contents inside this folder?[/bold red]")
    else:
        ans = input("WARNING: Are you sure you want to permanently delete all contents inside this folder? (y/n): ").strip().lower()
        confirmed = ans in ['y', 'yes']

    if confirmed:
        # Perform cleanup
        deleted_count = 0
        errors_count = 0
        
        if HAS_RICH:
            console.print("\n[bold red]Starting cleanup...[/bold red]")
        else:
            print("\nStarting cleanup...")

        for item in all_items:
            item_path = os.path.join(abs_path, item)
            try:
                if os.path.isdir(item_path):
                    shutil.rmtree(item_path)
                else:
                    os.remove(item_path)
                
                deleted_count += 1
                if HAS_RICH:
                    console.print(f"  [red]- Deleted:[/red] {item}")
                else:
                    print(f"  - Deleted: {item}")
            except Exception as e:
                errors_count += 1
                if HAS_RICH:
                    console.print(f"  [bold yellow]! Failed to delete {item}:[/bold yellow] {e}")
                else:
                    print(f"  ! Failed to delete {item}: {e}")

        # Final status report
        if HAS_RICH:
            console.print(f"\n[bold green]Cleanup completed successfully![/bold green] Deleted {deleted_count} items. Errors encountered: {errors_count}.\n")
        else:
            print(f"\nCleanup completed successfully! Deleted {deleted_count} items. Errors encountered: {errors_count}.\n")
    else:
        if HAS_RICH:
            console.print("[yellow]Cleanup aborted by user. No files were deleted.[/yellow]\n")
        else:
            print("Cleanup aborted by user. No files were deleted.\n")


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nExecution interrupted by user.")
        sys.exit(0)

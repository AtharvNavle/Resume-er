import click
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from pathlib import Path
from typing import Optional
import logging

from main import ResumeTailor
from models import TailorRequest
from config import settings

console = Console()

# Suppress ollama debug logs
logging.getLogger("ollama").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)


@click.group()
def cli():
    """resume-er: Tailor your LaTeX resume to job descriptions using local LLM"""
    pass


@cli.command()
@click.argument('tex_file', type=click.Path(exists=True, path_type=Path))
@click.option('--output', '-o', type=click.Path(path_type=Path), help="Output JSON path")
def parse(tex_file: Path, output: Optional[Path]):
    """Parse master LaTeX resume to JSON."""
    tailor = ResumeTailor()
    
    with console.status("[bold cyan]Parsing LaTeX resume..."):
        resume = tailor.parser.parse_file(str(tex_file))
    
    # Cache
    if output:
        output.write_text(resume.model_dump_json(indent=2))
        console.print(f"[green]OK[/green] Saved to {output}")
    else:
        settings.master_resume_json.parent.mkdir(parents=True, exist_ok=True)
        settings.master_resume_json.write_text(resume.model_dump_json(indent=2))
        console.print(f"[green]OK[/green] Cached to {settings.master_resume_json}")
    
    # Display summary
    table = Table(title="Resume Summary")
    table.add_column("Section", style="cyan")
    table.add_column("Count", style="green")
    table.add_row("Name", resume.name)
    table.add_row("Skills Categories", str(len(resume.skills)))
    table.add_row("Experience Entries", str(len(resume.experience)))
    table.add_row("Projects", str(len(resume.projects)))
    table.add_row("Education", str(len(resume.education)))
    table.add_row("Certifications", str(len(resume.certifications)))
    console.print(table)


@cli.command()
@click.option('--jd', '-j', type=click.Path(exists=True, path_type=Path), required=True, help="Path to job description text file")
@click.option('--company', '-c', default="", help="Company name")
@click.option('--role', '-r', default="", help="Role title")
@click.option('--focus', '-f', default="", help="Comma-separated focus areas (backend,ai,cloud)")
@click.option('--output-dir', '-d', type=click.Path(path_type=Path), default="", help="Output directory")
@click.option('--no-pdf', is_flag=True, help="Skip PDF generation")
def tailor(jd: Path, company: str, role: str, focus: str, output_dir: Path, no_pdf: bool):
    """Tailor resume to job description."""
    
    jd_text = jd.read_text(encoding='utf-8')
    focus_areas = [f.strip() for f in focus.split(',') if f.strip()]
    
    request = TailorRequest(
        jd_text=jd_text,
        company_name=company,
        role_title=role,
        focus_areas=focus_areas
    )
    
    tailor = ResumeTailor()
    
    console.print("[cyan]Loading master resume...[/cyan]")
    tailor.load_master_resume()
    
    console.print("[cyan]Tailoring with LLM...[/cyan]")
    response = tailor.tailor(request)
    
    if not response.success:
        console.print(f"[red]FAILED[/red] Tailoring failed: {response.error}")
        raise click.Abort()
    
    # Success output
    console.print(Panel.fit(
        f"[green]OK Resume tailored successfully![/green]\n"
        f"Company: {company or 'Not specified'}\n"
        f"Role: {role or 'Not specified'}\n"
        f"PDF: {response.pdf_path or 'Skipped'}",
        title="Success"
    ))
    
    if response.changes_summary:
        console.print("\n[bold]Changes made:[/bold]")
        for change in response.changes_summary:
            # Replace Unicode chars for Windows console compatibility
            safe_change = change.replace('\u2192', '->').replace('\u2713', 'OK').replace('\u2717', 'X')
            console.print(f"  - {safe_change}")
    
    # Copy to output dir if specified
    if output_dir and response.pdf_path:
        output_dir.mkdir(parents=True, exist_ok=True)
        import shutil
        dest = output_dir / Path(response.pdf_path).name
        shutil.copy2(response.pdf_path, dest)
        console.print(f"[green]OK[/green] Copied to {dest}")


@cli.command()
@click.option('--host', default="127.0.0.1", help="Host to bind")
@click.option('--port', default=8765, help="Port to bind")
@click.option('--reload/--no-reload', default=True, help="Auto-reload on changes")
def serve(host: str, port: int, reload: bool):
    """Start the web UI server."""
    import uvicorn
    console.print(f"[cyan]Starting resume-er web UI at http://{host}:{port}[/cyan]")
    uvicorn.run("web_app:app", host=host, port=port, reload=reload)


@cli.command()
def history():
    """Show generation history."""
    tailor = ResumeTailor()
    records = tailor.get_history()
    
    if not records:
        console.print("[yellow]No generation history found.[/yellow]")
        return
    
    table = Table(title="Generation History")
    table.add_column("ID", style="cyan")
    table.add_column("Company", style="green")
    table.add_column("Role", style="yellow")
    table.add_column("Date", style="blue")
    table.add_column("PDF", style="magenta")
    
    for r in reversed(records[-20:]):
        table.add_row(
            r.id[:30],
            r.company_name or "-",
            r.role_title or "-",
            r.created_at.strftime("%Y-%m-%d %H:%M"),
            "OK" if r.pdf_path else "FAILED"
        )
    
    console.print(table)


@cli.command()
def check():
    """Check system dependencies."""
    from llm_client import LLMClient
    from compiler import PDFCompiler
    
    console.print("[bold]System Check[/bold]\n")
    
    # Check pdflatex
    compiler = PDFCompiler()
    if compiler._check_pdflatex():
        console.print("[green]OK pdflatex available[/green]")
    else:
        console.print("[red]FAILED pdflatex not found[/red]")
        console.print("  Install: MiKTeX (Windows), MacTeX (macOS), texlive (Linux)")
    
    # Check Ollama
    llm = LLMClient()
    if llm.check_connection():
        console.print(f"[green]OK Ollama connected (model: {llm.model})[/green]")
    else:
        console.print(f"[red]FAILED Ollama not available or model '{llm.model}' not found[/red]")
        console.print(f"  Run: ollama pull {llm.model}")
    
    # Check master resume
    if settings.master_resume_json.exists():
        console.print("[green]OK Master resume cached[/green]")
    elif settings.master_resume_tex.exists():
        console.print("[yellow]WARNING Master resume .tex found but not parsed[/yellow]")
    else:
        console.print("[red]FAILED No master resume found[/red]")


if __name__ == "__main__":
    cli()
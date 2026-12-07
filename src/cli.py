"""Command-line interface for the Nathanification Machine."""

import json
import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.markdown import Markdown

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from .rules.engine import RuleEngine
from .ingest.extractor import extract_text
from .reports.generator import generate_markdown_report, save_report
from .rewriting.cli import api_check, api_scope, experiment, feedback, review_packet, rewrite
from .rewriting.prepared import prepared


console = Console()


@click.group()
@click.version_option(version="0.1.0", prog_name="nathanify")
def main():
    """Nathanification Machine - Prose style analysis for scholarly writing."""
    pass


@main.command()
@click.argument("file", type=click.Path(exists=True))
@click.option("--output", "-o", type=click.Path(), help="Output directory for reports")
@click.option("--min-severity", "-s", 
              type=click.Choice(["info", "low", "medium", "high"]),
              default="low",
              help="Minimum severity to display")
@click.option("--config", "-c", type=click.Path(exists=True),
              help="Path to config directory")
@click.option("--format", "-f",
              type=click.Choice(["rich", "markdown", "json"]),
              default="rich",
              help="Output format")
def analyze(file: str, output: Optional[str], min_severity: str, 
            config: Optional[str], format: str):
    """Analyze a document for style issues.
    
    FILE can be a .txt, .md, .pdf, .docx, or .odt file.
    """
    file_path = Path(file)
    config_dir = Path(config) if config else Path("config")
    
    # Extract text
    console.print(f"[blue]Analyzing:[/blue] {file_path.name}")
    
    text = extract_text(file_path)
    if not text:
        console.print("[red]Error:[/red] Could not extract text from file")
        raise SystemExit(1)
    
    # Initialize engine and analyze
    engine = RuleEngine(config_dir)
    result = engine.analyze(text)
    
    # Filter by severity
    severity_order = {"info": 0, "low": 1, "medium": 2, "high": 3, "error": 4}
    min_level = severity_order.get(min_severity, 1)
    filtered_flags = [
        f for f in result.flags
        if severity_order.get(f.severity, 1) >= min_level
    ]
    
    if format == "rich":
        _display_rich_report(result, filtered_flags)
    elif format == "markdown":
        console.print(generate_markdown_report(result))
    elif format == "json":
        from .reports.generator import generate_json_report
        console.print(generate_json_report(result))
    
    # Save reports if output specified
    if output:
        output_dir = Path(output)
        paths = save_report(result, output_dir, file_path.stem)
        console.print(f"\n[green]Reports saved to:[/green] {output_dir}")
        for fmt, path in paths.items():
            console.print(f"  - {fmt}: {path.name}")


def _display_rich_report(result, filtered_flags):
    """Display analysis results using Rich formatting."""
    # Summary panel
    summary = f"""
**Word count:** {result.word_count}
**Sentences:** {result.sentence_count}
**Passive density:** {result.passive_density:.1f} per 100 words
**AI prose score:** {result.ai_score:.2f} (0=human, 1=AI-like)
**Issues found:** {len(filtered_flags)}
"""
    console.print(Panel(Markdown(summary), title="Summary", border_style="blue"))
    
    # Script distribution
    if result.script_distribution:
        script_table = Table(title="Script Distribution")
        script_table.add_column("Script", style="cyan")
        script_table.add_column("Characters", justify="right")
        
        for script, count in sorted(result.script_distribution.items(), key=lambda x: -x[1]):
            script_table.add_row(script, str(count))
        
        console.print(script_table)
    
    # Issues table
    if filtered_flags:
        issues_table = Table(title="Style Issues")
        issues_table.add_column("Sev", style="bold", width=4)
        issues_table.add_column("Category", style="cyan", width=12)
        issues_table.add_column("Text", style="yellow", max_width=30)
        issues_table.add_column("Suggestion", max_width=40)
        
        severity_colors = {
            "error": "red",
            "high": "red",
            "medium": "yellow",
            "low": "blue",
            "info": "dim"
        }
        
        for flag in filtered_flags[:50]:  # Limit display
            color = severity_colors.get(flag.severity, "white")
            issues_table.add_row(
                f"[{color}]{flag.severity[:3].upper()}[/{color}]",
                flag.category,
                flag.text_span[:30] + ("..." if len(flag.text_span) > 30 else ""),
                flag.suggestion[:40] + ("..." if len(flag.suggestion) > 40 else "")
            )
        
        console.print(issues_table)
        
        if len(filtered_flags) > 50:
            console.print(f"[dim]... and {len(filtered_flags) - 50} more issues[/dim]")
    else:
        console.print("[green]No style issues found at this severity level![/green]")


@main.command()
@click.argument("directory", type=click.Path(exists=True))
@click.option("--output", "-o", type=click.Path(), default="data/processed",
              help="Output directory for processed corpus")
def ingest(directory: str, output: str):
    """Ingest a corpus directory and extract text.
    
    DIRECTORY should contain documents in PDF, Word, or ODT format.
    """
    from .ingest.extractor import extract_all_from_directory
    import json
    
    dir_path = Path(directory)
    output_dir = Path(output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    console.print(f"[blue]Ingesting corpus from:[/blue] {dir_path}")
    
    # Extract all documents
    documents = extract_all_from_directory(dir_path)
    
    console.print(f"[green]Extracted:[/green] {len(documents)} documents")
    
    # Save documents.jsonl
    docs_path = output_dir / "documents.jsonl"
    with open(docs_path, "w", encoding="utf-8") as f:
        for i, (path, text) in enumerate(documents.items()):
            doc = {
                "id": i,
                "path": str(path.relative_to(dir_path)),
                "filename": path.name,
                "text_length": len(text),
                "word_count": len(text.split()),
            }
            f.write(json.dumps(doc, ensure_ascii=False) + "\n")
    
    console.print(f"[green]Saved:[/green] {docs_path}")
    
    # Save full texts
    texts_path = output_dir / "texts.jsonl"
    with open(texts_path, "w", encoding="utf-8") as f:
        for i, (path, text) in enumerate(documents.items()):
            doc = {
                "id": i,
                "path": str(path.relative_to(dir_path)),
                "text": text,
            }
            f.write(json.dumps(doc, ensure_ascii=False) + "\n")
    
    console.print(f"[green]Saved:[/green] {texts_path}")


@main.command()
@click.argument("text", required=False)
@click.option("--file", "-f", type=click.Path(exists=True),
              help="Read text from file instead of argument")
def quick(text: Optional[str], file: Optional[str]):
    """Quick analysis of a text snippet or file.
    
    Prints flagged issues inline with the text.
    """
    if file:
        text = extract_text(Path(file))
    elif not text:
        # Read from stdin
        text = sys.stdin.read()
    
    if not text:
        console.print("[red]Error:[/red] No text provided")
        raise SystemExit(1)
    
    engine = RuleEngine(Path("config"))
    result = engine.analyze(text)
    
    # Simple inline display
    console.print("\n[bold]Analysis:[/bold]\n")
    
    if result.flags:
        for flag in result.flags:
            severity_colors = {
                "error": "red", "high": "red",
                "medium": "yellow", "low": "blue", "info": "dim"
            }
            color = severity_colors.get(flag.severity, "white")
            console.print(f"[{color}]• {flag.text_span}[/{color}]")
            console.print(f"  [dim]{flag.suggestion}[/dim]\n")
    else:
        console.print("[green]No issues found![/green]")
    
    console.print(f"\n[dim]AI score: {result.ai_score:.2f} | Passive density: {result.passive_density:.1f}[/dim]")


@main.command()
@click.argument("text", required=False)
@click.option("--file", "-f", type=click.Path(exists=True),
              help="Read text from file instead of argument")
@click.option("--from", "from_scheme", type=click.Choice(["wylie", "phonemic"]),
              default="wylie", help="Source transliteration scheme")
@click.option("--to", "to_scheme", type=click.Choice(["wylie", "phonemic"]),
              default="phonemic", help="Target transliteration scheme")
@click.option("--language", "-l", type=click.Choice(["tibetan", "sanskrit", "chinese"]),
              default="tibetan", help="Language")
def convert(text: Optional[str], file: Optional[str], from_scheme: str, 
            to_scheme: str, language: str):
    """Convert between transliteration schemes.
    
    Examples:
        nathanify convert "bka' 'gyur" --from wylie --to phonemic
        nathanify convert "bkaḫ ḫgyur" --from phonemic --to wylie
    """
    from .rules.transliteration_converter import TibetanTransliterationConverter
    
    if file:
        text = Path(file).read_text()
    elif not text:
        text = sys.stdin.read().strip()
    
    if not text:
        console.print("[red]Error:[/red] No text provided")
        raise SystemExit(1)
    
    if language == "tibetan":
        converter = TibetanTransliterationConverter()
        
        if from_scheme == "wylie" and to_scheme == "phonemic":
            result = converter.wylie_to_phonemic(text)
        elif from_scheme == "phonemic" and to_scheme == "wylie":
            result = converter.phonemic_to_wylie(text)
        else:
            result = type('obj', (object,), {'converted': text, 'changes': []})()
        
        console.print(f"\n[bold]Input ({from_scheme}):[/bold]  {text}")
        console.print(f"[bold]Output ({to_scheme}):[/bold] {result.converted}")
        
        if result.changes:
            console.print(f"\n[dim]Changes made: {len(result.changes)}[/dim]")
    else:
        console.print(f"[yellow]Warning:[/yellow] {language} conversion not yet implemented")


@main.command()
@click.argument("file", type=click.Path(exists=True, dir_okay=False, path_type=Path))
def architecture(file: Path):
    """Inventory sections, blocks and notes in a Pandoc Markdown manuscript."""
    from .editorial.architecture import inventory

    click.echo(json.dumps(inventory(file), indent=2, ensure_ascii=False))


@main.command("map-check")
@click.argument("file", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option("--source", type=click.Path(exists=True, dir_okay=False, path_type=Path),
              help="Verify edition bytes and, for Markdown, the mapped source cues.")
def map_check(file: Path, source: Path | None):
    """Validate an argument map and optionally verify its source edition."""
    from .editorial.argument import validate_map

    try:
        record = validate_map(file, source)
    except (OSError, ValueError) as exc:
        raise click.ClickException(str(exc)) from exc

    check = "record only"
    if source is not None:
        check = "edition SHA-256"
        if record["source"]["locator"] == "lines":
            check += " and line cues"
    click.echo(f"{record['source']['id']} — {len(record['nodes'])} nodes, "
               f"{len(record['steps'])} reasoning steps ({check})")


@main.command("corpus-audit")
@click.option("--root", type=click.Path(exists=True, file_okay=False, path_type=Path),
              default=".", help="Repository or snapshot root.")
@click.option("--replay", is_flag=True, help="Replay two curated-profile producers in memory.")
def corpus_audit(root: Path, replay: bool):
    """Inventory local corpus snapshots and profile files without rewriting them."""
    from .editorial.corpus_audit import audit

    click.echo(json.dumps(audit(root, replay), indent=2, ensure_ascii=False))


main.add_command(rewrite)
main.add_command(experiment)
main.add_command(feedback)
main.add_command(review_packet)
main.add_command(api_check)
main.add_command(api_scope)
main.add_command(prepared)

if __name__ == "__main__":
    main()

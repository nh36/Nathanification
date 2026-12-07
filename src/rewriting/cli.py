"""Click entry points for rewriting and local experimental review."""

from pathlib import Path

import click
import yaml

from .backend import LocalChat
from .experiment import execute, load_config, package_review, record_feedback
from .pipeline import CONDITIONS, atomic

INPUT = click.Path(exists=True, dir_okay=False, path_type=Path)


def model_options(function):
    for option in (
        click.option("--config", type=INPUT, required=True),
        click.option("--endpoint", envvar="NATHANIFY_ENDPOINT", default="http://127.0.0.1:11434/v1",
                     show_default=True),
        click.option("--workspace", type=click.Path(file_okay=False, path_type=Path),
                     default=Path("outputs/rewriting")),
    ):
        function = option(function)
    return function


@click.command()
@click.argument("input_file", type=INPUT)
@click.option("--output", "-o", required=True, type=click.Path(dir_okay=False, path_type=Path))
@click.option("--condition", type=click.Choice(list(CONDITIONS)), default="F")
@model_options
def rewrite(input_file, output, condition, config, endpoint, workspace):
    """Rewrite the prose in a plain text or Markdown file with a local LLM."""
    try:
        if input_file.resolve() == output.resolve() or output.exists():
            raise ValueError("Choose a new output file; existing files are not replaced")
        directory, results = execute(input_file, load_config(config), workspace,
                                     LocalChat(endpoint), (condition,), 1)
        source = directory / "private" / results[0]["id"] / "output.md"
        if not results[0]["released"]:
            raise ValueError(f"Revision withheld by verification. See {source.parent}/result.json")
        atomic(output, source.read_bytes().decode("utf-8"))
    except (OSError, ValueError, KeyError) as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(f"{output} (audit: {directory / 'private'})")


@click.command("rewrite-experiment")
@click.argument("input_file", type=INPUT)
@click.option("--condition", type=click.Choice(list(CONDITIONS)), multiple=True)
@click.option("--repeats", type=click.IntRange(min=1), default=2, show_default=True)
@click.option("--model", help="Override the local model ID for this recorded comparison.")
@click.option("--interface", type=click.Choice(["natural", "masked"]))
@click.option("--granularity", type=click.Choice(["paragraph", "section"]))
@click.option("--intervention", type=click.Choice(["conservative", "moderate", "substantial"]))
@click.option("--surface", is_flag=True,
              help="Give the editor the forms directly, then check them against the masks.")
@click.option("--recover-from", type=click.Path(exists=True, file_okay=False, path_type=Path),
              help="Replay recorded generations, restoring invalid paragraphs before verification.")
@model_options
def experiment(input_file, condition, repeats, model, interface, granularity, intervention,
               surface, recover_from, config, endpoint, workspace):
    """Run or resume a controlled comparison without revealing blind conditions."""
    try:
        plan = load_config(config)
        if plan["version"] == 1 and (interface or granularity):
            raise ValueError("--interface and --granularity require a version 2 plan")
        if plan["version"] == 2 and surface:
            raise ValueError("--surface is for version 1; use --interface natural in version 2")
        if model is not None:
            plan["model"] = model
        if interface is not None:
            plan["interface"] = interface
        if granularity is not None:
            plan["granularity"] = granularity
        if intervention is not None:
            plan["intervention"] = intervention
        if surface:
            plan["surface_mode"] = True
        if recover_from is not None:
            plan["recover_blocks"] = True
        directory, _ = execute(input_file, plan, workspace, LocalChat(endpoint),
                               tuple(dict.fromkeys(condition)) or tuple(CONDITIONS), repeats,
                               recover_from=recover_from)
    except (OSError, ValueError, KeyError) as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(f"Blind review packet: {directory / 'review'}")


@click.command("rewrite-review")
@click.argument("sessions", nargs=-1, required=True,
                type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--output", required=True, type=click.Path(file_okay=False, path_type=Path))
def review_packet(sessions, output):
    """Package distinct released changes across sessions without exposing conditions."""
    try:
        if output.exists():
            raise ValueError("Choose a new output directory")
        package_review(output, list(sessions))
    except (OSError, ValueError, KeyError) as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(output / "author-review.zip")


@click.command("rewrite-feedback")
@click.argument("session", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.argument("candidate")
@click.argument("decision", type=INPUT)
def feedback(session, candidate, decision):
    """Save a YAML author decision against a blinded candidate ID."""
    try:
        path = record_feedback(session, candidate, yaml.safe_load(decision.read_text("utf-8")))
    except (OSError, ValueError, yaml.YAMLError) as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(f"Feedback saved: {path.name}")

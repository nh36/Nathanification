"""Click entry points for rewriting and local experimental review."""

from pathlib import Path

import click
import yaml

from .backend import LocalChat
from .experiment import execute, inputs, load_config, package_review, record_feedback
from .openai_backend import OpenAIResponses
from .pipeline import CONDITIONS, atomic, call, json_text, response_text
from .resources import sha

INPUT = click.Path(exists=True, dir_okay=False, path_type=Path)


def model_options(function):
    for option in (
        click.option("--config", type=INPUT, required=True),
        click.option("--authorization", type=INPUT,
                     help="Local, reviewed scope approval for OpenAI submissions."),
        click.option("--endpoint", envvar="NATHANIFY_ENDPOINT", default="http://127.0.0.1:11434/v1",
                     show_default=True),
        click.option("--workspace", type=click.Path(file_okay=False, path_type=Path),
                     default=Path("outputs/rewriting")),
    ):
        function = option(function)
    return function


def choose_backend(plan, endpoint, workspace):
    name = plan.get("backend", "local")
    if name == "local":
        return LocalChat(endpoint)
    if name == "openai" and plan["version"] == 3:
        return OpenAIResponses(plan["openai"], workspace / "openai-spend.sqlite3")
    raise ValueError("Choose local or use a version 3 plan with the OpenAI backend")


def permission(path):
    return yaml.safe_load(path.read_text("utf-8")) if path else None


@click.command()
@click.argument("input_file", type=INPUT)
@click.option("--output", "-o", required=True, type=click.Path(dir_okay=False, path_type=Path))
@click.option("--condition", type=click.Choice(list(CONDITIONS)))
@model_options
def rewrite(input_file, output, condition, config, endpoint, workspace, authorization):
    """Produce a reviewable rewrite of a plain text or Markdown file."""
    try:
        if input_file.resolve() == output.resolve() or output.exists():
            raise ValueError("Choose a new output file; existing files are not replaced")
        plan = load_config(config)
        condition = condition or ("B" if plan["version"] == 3 else "F")
        backend = choose_backend(plan, endpoint, workspace)
        directory, results = execute(input_file, plan, workspace, backend, (condition,), 1,
                                     authorization=permission(authorization))
        source = directory / "private" / results[0]["id"] / "output.md"
        if not results[0]["released"]:
            raise ValueError(f"Revision withheld by verification. See {source.parent}/result.json")
        atomic(output, source.read_bytes().decode("utf-8"))
    except (OSError, ValueError, KeyError) as exc:
        raise click.ClickException(str(exc)) from exc
    status = "Draft pending author approval: " if plan.get("backend") == "openai" else ""
    click.echo(f"{status}{output} (audit: {directory / 'private'})")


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
               surface, recover_from, config, endpoint, workspace, authorization):
    """Run or resume a controlled comparison without revealing blind conditions."""
    try:
        plan = load_config(config)
        if plan["version"] == 1 and (interface or granularity):
            raise ValueError("--interface and --granularity require a version 2 or 3 plan")
        if plan["version"] != 1 and surface:
            raise ValueError("--surface is for version 1; use --interface natural instead")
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
        conditions = tuple(dict.fromkeys(condition)) or tuple(
            "ABCDE" if plan["version"] == 3 else CONDITIONS
        )
        backend = choose_backend(plan, endpoint, workspace)
        directory, _ = execute(input_file, plan, workspace, backend, conditions, repeats,
                               recover_from=recover_from, authorization=permission(authorization))
    except (OSError, ValueError, KeyError) as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(f"Blind review packet: {directory / 'review'}")


@click.command("rewrite-api-scope")
@click.argument("input_file", type=INPUT)
@click.option("--config", type=INPUT, required=True)
@click.option("--condition", type=click.Choice(list("ABCDE")), multiple=True)
@click.option("--repeats", type=click.IntRange(min=1), default=2)
@click.option("--review-copy", type=click.Path(dir_okay=False, path_type=Path),
              help="Write a private copy of the exact input, resource pool and plan for review.")
def api_scope(input_file, config, condition, repeats, review_copy):
    """Show the exact local transmission scope, without contacting OpenAI."""
    try:
        plan = load_config(config)
        if plan["version"] != 3 or plan.get("backend") != "openai":
            raise ValueError("Use a version 3 OpenAI plan for scope review")
        document, resources, scope = inputs(
            input_file, plan, tuple(dict.fromkeys(condition)) or tuple("ABCDE"), repeats, Path(".")
        )
        if review_copy:
            if review_copy.exists():
                raise ValueError("Choose a new private review-copy path")
            atomic(review_copy, json_text({"scope": scope, "plan": plan,
                                          "read_only_context": document.text,
                                          "selected_resources": resources}))
    except (OSError, ValueError, KeyError) as exc:
        raise click.ClickException(str(exc)) from exc
    entries = [*resources["general"], *resources["targeted"],
               *(r["example"] for r in resources.get("pool", []))]
    examples = {r["sha256"]: {"work": r["work"], "locus": r["locus"]} for r in entries}
    click.echo(json_text({
        **scope, "scope_sha256": sha(json_text(scope)), "provider": "openai", "examples": examples,
        "contains_complete_read_only_input": True,
    }))


@click.command("rewrite-api-check")
@click.option("--config", type=INPUT, required=True)
@click.option("--workspace", type=click.Path(file_okay=False, path_type=Path),
              default=Path("outputs/rewriting/api-smoke"))
def api_check(config, workspace):
    """Check account access and the Responses endpoint using synthetic text only."""
    try:
        plan = load_config(config)
        backend = OpenAIResponses(plan["openai"], workspace / "openai-spend.sqlite3")
        models = {plan["model"], plan.get("verify_model") or plan["model"]}
        stages = list(plan["operations"].values())
        stages.extend(s for arm in plan.get("conditions", {}).values() for s in arm.values())
        models.update(s["model"] for s in stages if "model" in s)
        for model in sorted(models):
            click.echo(f"Available to API project: {backend.verify_model(model)}")
            system = "Reply briefly with a sentence acknowledging this synthetic connectivity test."
            path = workspace / sha(json_text({"model": model, "sdk": backend.sdk_version}))
            record = call(path, "synthetic-smoke", backend, model, {"max_output_tokens": 512},
                          system, "This is a synthetic connectivity check.", templates={})
            response_text(record)
            click.echo(f"Synthetic response recorded: {record['reply']['response_id']}")
    except (OSError, ValueError, KeyError) as exc:
        raise click.ClickException(str(exc)) from exc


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

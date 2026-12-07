"""Versioned experiment plans, restartable runs and blind author review."""

import difflib
import json
import random
import secrets
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import yaml

from .backend import Backend
from .document import Document
from .pipeline import VERSION, atomic, json_text, run
from .prompt_plan import PromptPlan
from .prose import revise
from .resources import prepare_resources, sha


def load_config(path: Path) -> dict:
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(config, dict) or config.get("version") not in (1, 2, 3):
        raise ValueError("Expected rewrite configuration version 1, 2 or 3")
    if not isinstance(config.get("settings"), dict) or not config.get("model"):
        raise ValueError("Configuration requires model and settings")
    return config


def revision_manifest() -> dict:
    package = Path(__file__).parent
    try:
        process = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=package, capture_output=True, text=True, check=False
        )
        commit = process.stdout.strip() or None
    except FileNotFoundError:
        commit = None
    return {"commit": commit,
            "files": {file.name: sha(file.read_bytes()) for file in sorted(package.glob("*.py"))}}


def diff(original: str, candidate: str) -> str:
    lines = difflib.unified_diff(
        original.splitlines(keepends=True), candidate.splitlines(keepends=True),
        fromfile="input.md", tofile="candidate.md",
    )
    return "".join(line if line.endswith("\n") else f"{line}\n\\ No newline at end of file\n"
                   for line in lines)


def call_totals(directory: Path) -> dict:
    stages = []
    failures = 0
    for path in directory.glob("*.json"):
        entry = json.loads(path.read_text("utf-8"))
        if path.stem.endswith("-transport-failures"):
            failures += len(entry)
        elif isinstance(entry, dict) and "reply" in entry and "request" in entry:
            stages.append(entry)
    replies = [s["reply"] for s in stages]
    totals = {}
    for field in ("input_tokens", "output_tokens", "total_tokens"):
        reported = [r["usage"][field] for r in replies if field in r["usage"]]
        totals[field] = sum(reported) if reported else None
    cached = [(r["usage"].get("input_tokens_details") or {}).get("cached_tokens")
              for r in replies]
    costs = [r["cost"] for r in replies if r["cost"] is not None]
    return {
        "completed_responses": len(replies), "transport_failure_records": failures,
        "reported_tokens": {**totals, "cached_input_tokens": sum(x for x in cached if x is not None)
                            if any(x is not None for x in cached) else None},
        "estimated_usd_for_metered_responses": round(sum(costs), 6) if costs else None,
        "responses_without_cost": len(replies) - len(costs),
        "recorded_seconds": sum(s["elapsed_seconds"] for s in stages),
    }


def inputs(path, config, conditions, repeats, root):
    modern = config.get("version") in (2, 3)
    modular = config.get("version") == 3
    document = Document.read(path, config.get("lock_blocks"), flexible=modern,
                             pandoc=modular and config.get("pandoc_inline", False),
                             abstract=modular and config.get("literal_abstract", False))
    if config.get("input_sha256", sha(document.text)) != sha(document.text):
        raise ValueError("Input checksum differs from the fixed experimental baseline")
    if modular and set(conditions) - set("ABCDE"):
        raise ValueError("Version 3 conditions are A through E")
    resources = {"general": [], "targeted": [], "analysis": []}
    enriched = config.get("enriched_conditions", "CD") if modular else "CDE"
    if set(conditions) & (set(enriched) | set("EF")) and config.get("examples"):
        args = (root, config["examples"], config.get("functions", []),
                set(config.get("exclude", [])), config.get("example_limit", 2))
        resources = prepare_resources(*args, include_pool="E" in conditions) if modular \
            else prepare_resources(*args)
    for c in conditions:
        key = "targeted" if modular or c != "C" else "general"
        if c in enriched and not resources[key]:
            raise ValueError(f"Condition {c} has no eligible {key} examples")
    scope = {
        "input_sha256": sha(document.text), "conditions": list(conditions), "repeats": repeats,
        "config_sha256": sha(json_text(config)), "resources_sha256": sha(json_text(resources)),
        "templates": PromptPlan(config).hashes() if modular else {},
    }
    if modular:
        scope["implementation"] = revision_manifest()["files"]
    return document, resources, scope


def execute(
    path: Path, config: dict, workspace: Path, backend: Backend,
    conditions: tuple[str, ...], repeats: int, root: Path = Path("."),
    recover_from: Path | None = None,
    authorization: dict | None = None,
) -> tuple[Path, list[dict]]:
    modern = config.get("version") in (2, 3)
    modular = config.get("version") == 3
    document, resources, scope = inputs(path, config, conditions, repeats, root)
    remote = getattr(backend, "provider", None) == "openai"
    if remote:
        if (not modular or not isinstance(authorization, dict)
                or authorization.get("provider") != "openai"
                or authorization.get("permission_to_transmit") is not True
                or authorization.get("scope_sha256") != sha(json_text(scope))):
            raise ValueError("OpenAI submission requires matching explicit transmission approval; "
                             "see rewrite-api-scope and the API guide")
    manifest = {
        "pipeline_version": VERSION, "config": config, "backend": backend.identity,
        "kind": backend.kind, "input_sha256": sha(document.text), "resources": resources,
        "conditions": list(conditions), "repeats": repeats,
    }
    if modern:
        if recover_from is not None:
            raise ValueError("Version 2 plans already include bounded repair and restoration")
        snapshots = config.get("model_provenance", {}).get("snapshots")
        models = {config["model"], config.get("verify_model") or config["model"]}
        if snapshots is not None and models - snapshots.keys():
            raise ValueError("Model override has no declared snapshot in this plan")
        manifest.update(pipeline_version=3, implementation=revision_manifest())
    if modular:
        manifest.update(pipeline_version=4, prompt_templates=scope["templates"])
    if remote:
        manifest.update(provider="openai", sdk_version=backend.sdk_version,
                        authorized_scope_sha256=sha(json_text(scope)),
                        final_release_authority="author")
    if recover_from is not None:
        old = json.loads((recover_from / "private" / "manifest.json").read_text("utf-8"))
        comparable = {**manifest, "config": {**old["config"]}}
        if not config.get("recover_blocks") or comparable != old or (
            {k: v for k, v in config.items() if k != "recover_blocks"} != old["config"]
        ):
            raise ValueError("Recovery replay must otherwise match the original experiment")
        manifest["recovered_from"] = sha(json_text(old))
    identifier = sha(json_text(manifest))
    directory = workspace / identifier
    atomic(directory / "private" / "manifest.json", json_text(manifest))
    atomic(directory / "private" / "input.md", document.text)
    results = []
    for condition in conditions:
        for replicate in range(1, repeats + 1):
            run_id = f"{condition}-{replicate:02d}"
            run_dir = directory / "private" / run_id
            if recover_from is not None:
                for stage in ("diagnosis.json", "generation.json"):
                    source = recover_from / "private" / run_id / stage
                    target = run_dir / stage
                    if source.is_file() and not target.exists():
                        atomic(target, source.read_text("utf-8"))
            runner = revise if modern else run
            output, record = runner(
                document, condition, config, resources, backend, run_dir, replicate
            )
            atomic(run_dir / "output.md", output)
            proposed = run_dir / "proposed.md"
            if proposed.exists():
                changes = diff(document.text, proposed.read_text("utf-8"))
                atomic(run_dir / "changes.diff", changes)
            record["id"] = run_id
            if remote:
                record["author_decision"] = "pending"
                record["api_totals"] = call_totals(run_dir)
            atomic(run_dir / "result.json", json_text(record))
            results.append(record)
    atomic(directory / "private" / "results.json", json_text(results))
    if modern:
        package_review(directory, [directory])
    else:
        blind_packet(directory, results)
    return directory, results


def package_review(directory: Path, sessions: list[Path]) -> None:
    """Blind and deduplicate released changes, retaining every run's provenance."""
    key = directory / "private" / "blind-key.json"
    if key.exists():
        return
    candidates = {}
    original = None
    for session in sessions:
        private = session / "private"
        baseline = (private / "input.md").read_bytes().decode()
        if original is not None and baseline != original:
            raise ValueError("Cannot combine review sessions with different baselines")
        original = baseline
        for row in json.loads((private / "results.json").read_text("utf-8")):
            if row["kind"] != "model" or not row["released"] or not row["changed"]:
                continue
            candidate = (private / row["id"] / "output.md").read_bytes().decode()
            digest = sha(candidate)
            if digest != row["output_sha256"]:
                raise ValueError("Candidate hash does not match the run record")
            if digest not in candidates:
                candidates[digest] = (candidate, [], [])
            candidates[digest][1].append({"session": session.name, "run": row["id"]})
            if "api_totals" in row:
                candidates[digest][2].append(row["targets"])
    if original is None:
        raise ValueError("At least one completed session is required")
    items = list(candidates.values())
    random.SystemRandom().shuffle(items)
    packet = directory / "review"
    labels = {}
    reading_copy = []
    atomic(packet / "baseline.md", original)
    for text, provenance, verification in items:
        label = f"candidate-{secrets.token_hex(6)}"
        labels[label] = provenance
        atomic(packet / f"{label}.md", text)
        atomic(packet / "diffs" / f"{label}.diff", diff(original, text))
        if verification:
            reading_copy.append(f"## {label}\n\n{text.rstrip()}\n")
            # Report final judgments, without details that reveal which prompts were used.
            checks = {}
            for record in verification:
                for paragraph, row in record.items():
                    if not isinstance(row, dict) or row.get("outcome") not in (
                        "accepted", "repaired",
                    ):
                        continue
                    final = (row.get("assembled_review") or row.get("repair_review")
                             or row.get("initial_review") or {})
                    checks[paragraph] = {name: result["verdict"] for name, result in final.items()}
            atomic(packet / "verification" / f"{label}.json", json_text({
                "automatic_gate": "eligible for author review",
                "author_decision": "pending",
                "changed_paragraph_checks": checks,
            }))
    if reading_copy:
        atomic(packet / "reading-copy.md", "\n".join([
            "# Author review\n", f"## Unchanged baseline\n\n{original.rstrip()}\n",
            *reading_copy,
        ]))
    atomic(packet / "review-order.json", json_text(list(labels)))
    atomic(packet / "README.txt", (
        "Read the baseline and the clean Markdown candidates in review-order.json. "
        "Judge scholarly fidelity, expository quality and authorial fidelity independently. "
        "The unchanged baseline may be preferable. Diffs are in a separate folder. "
        "API alternatives are also collected in reading-copy.md when available; "
        "see verification/ for the final machine checks.\n"
    ))
    with ZipFile(directory / "author-review.zip", "w", compression=ZIP_DEFLATED) as archive:
        for file in sorted(packet.rglob("*")):
            if file.is_file():
                archive.write(file, file.relative_to(packet))
    (directory / "author-review.zip").chmod(0o600)
    atomic(key, json_text(labels))


def blind_packet(directory: Path, results: list[dict]) -> None:
    key = directory / "private" / "blind-key.json"
    if key.exists():
        return
    candidates = [r["id"] for r in results if r["kind"] == "model" and r["released"]]
    random.SystemRandom().shuffle(candidates)
    labels = {}
    packet = directory / "review"
    baseline = directory / "private" / "input.md"
    atomic(packet / "baseline.md", baseline.read_text(encoding="utf-8"))
    for run_id in candidates:
        label = "candidate-" + secrets.token_hex(4)
        labels[label] = run_id
        source = directory / "private" / run_id
        atomic(packet / f"{label}.md", (source / "output.md").read_text(encoding="utf-8"))
        atomic(packet / f"{label}.diff", (source / "changes.diff").read_text(encoding="utf-8"))
    atomic(packet / "review-order.json", json_text(list(labels)))
    atomic(packet / "README.txt", (
        "Review candidates in review-order.json. Rate scholarly fidelity, expository quality "
        "and authorial fidelity separately. An unchanged baseline may be preferable. "
        "Do not inspect the private directory before recording decisions.\n"
    ))
    atomic(key, json_text(labels))


def record_feedback(directory: Path, candidate: str, decision: dict) -> Path:
    order = json.loads((directory / "review" / "review-order.json").read_text("utf-8"))
    if candidate != "baseline" and candidate not in order:
        raise ValueError("Candidate is not in the blind review packet")
    if not isinstance(decision, dict) or decision.get("decision") not in {
        "accept", "modify", "reject", "defer",
    }:
        raise ValueError("Feedback requires decision: accept, modify, reject, or defer")
    entry = {
        "version": 1, "candidate": candidate, "candidate_sha256": sha(
            (directory / "review" / f"{candidate}.md").read_bytes()
        ), "recorded_at": datetime.now(timezone.utc).isoformat(), "feedback": decision,
    }
    path = directory / "private" / "feedback" / f"{sha(json_text(entry))}.json"
    atomic(path, json_text(entry))
    return path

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
from .prose import revise
from .resources import prepare_resources, sha


def load_config(path: Path) -> dict:
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(config, dict) or config.get("version") not in (1, 2):
        raise ValueError("Expected rewrite configuration version 1 or 2")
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


def execute(
    path: Path, config: dict, workspace: Path, backend: Backend,
    conditions: tuple[str, ...], repeats: int, root: Path = Path("."),
    recover_from: Path | None = None,
) -> tuple[Path, list[dict]]:
    modern = config.get("version") == 2
    document = Document.read(path, config.get("lock_blocks"), flexible=modern)
    if config.get("input_sha256", sha(document.text)) != sha(document.text):
        raise ValueError("Input checksum differs from the fixed experimental baseline")
    resources = {"general": [], "targeted": [], "analysis": []}
    if set(conditions) & set("CDEF") and config.get("examples"):
        resources = prepare_resources(
            root, config["examples"], config.get("functions", []),
            set(config.get("exclude", [])), config.get("example_limit", 2),
        )
    for c in conditions:
        key = "general" if c == "C" else "targeted"
        if c in "CDE" and not resources[key]:
            raise ValueError(f"Condition {c} has no eligible {key} examples")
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
                candidates[digest] = (candidate, [])
            candidates[digest][1].append({"session": session.name, "run": row["id"]})
    if original is None:
        raise ValueError("At least one completed session is required")
    items = list(candidates.values())
    random.SystemRandom().shuffle(items)
    packet = directory / "review"
    labels = {}
    atomic(packet / "baseline.md", original)
    for text, provenance in items:
        label = f"candidate-{secrets.token_hex(6)}"
        labels[label] = provenance
        atomic(packet / f"{label}.md", text)
        atomic(packet / "diffs" / f"{label}.diff", diff(original, text))
    atomic(packet / "review-order.json", json_text(list(labels)))
    atomic(packet / "README.txt", (
        "Read the baseline and the clean Markdown candidates in review-order.json. "
        "Judge scholarly fidelity, expository quality and authorial fidelity independently. "
        "The unchanged baseline may be preferable. Diffs are in a separate folder.\n"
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

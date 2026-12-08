"""User-operated runner for frozen rewriting comparisons."""

import os
import secrets
import sqlite3
from contextlib import closing
from dataclasses import asdict
from decimal import Decimal
from functools import partial
from pathlib import Path
from random import SystemRandom
from zipfile import ZIP_DEFLATED, ZipFile

import click

from .experiment import load_config
from .openai_backend import (
    MICRO,
    OpenAIResponses,
    pricing_rates,
    request_body,
    request_reservation,
    usd,
)
from .pipeline import atomic, json_text, parse_object
from .resources import sha

ROOT = Path("outputs/rewriting")
WORKSPACE = ROOT / "hay-direct-imitation"
REPLICATION = ROOT / "hay-direct-imitation-replication-v1"
REFERENCE_SELECTION = ROOT / "reference-selection-v1"
BASELINE = WORKSPACE / "baselines/v1"
BASELINE_REQUEST_SHA = "c62495e0b974f61e759c2bf3942d8b34f69fde7320e3d3ab5ef81c4ee5d672d7"
REFERENCE_ARMS = ("A", "B", "C", "D")
REFERENCE_START = "<authentic-reference>\n"
REFERENCE_END = "\n</authentic-reference>\n\n"
LEDGER = ROOT / "hay-style-correction/trial/private/spend.sqlite3"
PLAN = Path("config/rewrite/mosquito-openai-v3.yaml")
ARMS = ("direct-imitation", "ordinary-edit")
MAX_USD = Decimal("1.84")
SHARED_LIMIT = Decimal("3")


def target_input(original):
    return f"<target>\n{original}\n</target>"


def read_request(body, body_sha, original, prices):
    if not isinstance(body, dict):
        raise ValueError("Expected a JSON request object")
    body = body.copy()
    system, payload, model = (body.pop(key) for key in ("instructions", "input", "model"))
    if (body.pop("store") is not False or model != "gpt-6.2-astra"
            or not isinstance(system, str) or not system.strip()
            or not isinstance(payload, str) or not payload.endswith(target_input(original))):
        raise ValueError("Request does not match the prepared stateless comparison")
    parameters = model, body, system, payload
    serialized = json_text(request_body(*parameters))
    if sha(serialized) != body_sha:
        raise ValueError("Request differs from the prepared preflight")
    _, out_rate, _, _, long_write = pricing_rates(prices, model)
    return parameters, request_reservation(serialized, body["max_output_tokens"],
                                           long_write, out_rate)


def read_prepared(workspace, prices):
    raw = (workspace / "proposed-requests.json").read_bytes()
    requests = parse_object(raw.decode("utf-8"))
    preflight = parse_object((workspace / "reference-and-preflight.json").read_text("utf-8"))
    witnesses = (workspace / "reading-copy-preflight.md").read_text("utf-8")
    _, original_heading, passages = witnesses.partition("\n## Frozen original\n\n")
    original, rejected_heading, rejected = passages.partition(
        "\n\n## Previously rejected revision\n\n"
    )
    rejected = rejected.removesuffix("\n")
    if (not original_heading or not rejected_heading or not original.strip()
            or not rejected.strip() or sha(original) != preflight["target"]["sha256"]):
        raise ValueError("Expected the pinned original and rejected revision in the reading copy")

    return raw, {"opening": read_pair(requests, preflight["requests"], original,
                                      {"original": original, "previously-rejected": rejected},
                                      prices)}


def read_pair(requests, preflight, original, witnesses, prices):
    if not isinstance(requests, dict) or set(requests) != set(ARMS):
        raise ValueError("Expected only the two prepared comparison requests")
    calls = {}
    for arm in ARMS:
        body = requests[arm]
        params, reserve = read_request(body, preflight[arm]["body_sha256"], original, prices)
        calls[arm] = body, params, reserve
    return witnesses, calls


def read_replication(workspace, prices):
    raw = (workspace / "proposed-requests.json").read_bytes()
    requests = parse_object(raw.decode("utf-8"))
    preflight = parse_object((workspace / "reference-and-preflight.json").read_text("utf-8"))
    targets = preflight["targets"]
    if (preflight["protocol"] != "hay-direct-imitation-replication-v1"
            or not 4 <= len(targets) <= 5 or set(targets) != set(requests)):
        raise ValueError("Expected four or five prepared replication pairs")
    groups = {}
    originals = set()
    for target, entry in targets.items():
        if not target.isascii() or not target.isalnum():
            raise ValueError("Replication target IDs must be ASCII alphanumeric")
        payload = requests[target]["ordinary-edit"]["input"]
        original = payload.removeprefix("<target>\n").removesuffix("\n</target>")
        if (not original.strip() or payload != target_input(original)
                or sha(original) != entry["original_sha256"] or original in originals):
            raise ValueError(f"{target}: expected a distinct pinned original")
        originals.add(original)
        groups[target] = read_pair(requests[target], entry["requests"], original,
                                   {"original": original}, prices)
    return raw, groups


def read_reference_selection(workspace, prices):
    raw = (workspace / "proposed-requests.json").read_bytes()
    requests = parse_object(raw.decode("utf-8"))
    preflight = parse_object((workspace / "reference-and-preflight.json").read_text("utf-8"))
    baseline = (BASELINE / "proposed-requests.json").read_bytes()
    if sha(baseline) != BASELINE_REQUEST_SHA or (
        preflight["baseline_requests_sha256"] != BASELINE_REQUEST_SHA
    ):
        raise ValueError("Reference selection must match the frozen baseline")
    frozen = parse_object(baseline.decode("utf-8"))["direct-imitation"]
    settings = {k: v for k, v in frozen.items() if k != "input"}
    fixed, sep, _ = frozen["input"].partition(REFERENCE_END)
    targets = preflight["targets"]
    if (not sep or preflight["protocol"] != "reference-selection-v1"
            or set(targets) != {"T1", "T2", "T3"} or set(targets) != set(requests)):
        raise ValueError("Expected three reference-selection targets")
    groups = {}
    originals = set()
    for target, entry in targets.items():
        if set(requests[target]) != set(REFERENCE_ARMS):
            raise ValueError(f"{target}: expected exactly four reference conditions")
        passages = set()
        references = set()
        calls = {}
        for arm in REFERENCE_ARMS:
            body = requests[target][arm]
            ref, sep, payload = body["input"].partition(REFERENCE_END)
            original = payload.removeprefix("<target>\n").removesuffix("\n</target>")
            if (not sep or not ref.startswith(REFERENCE_START)
                    or (arm == "A" and ref != fixed) or not original.strip()
                    or payload != target_input(original)
                    or sha(original) != entry["original_sha256"]
                    or {k: v for k, v in body.items() if k != "input"} != settings):
                raise ValueError(f"{target}/{arm}: target, framing or frozen settings differ")
            records = entry["requests"][arm]
            if sha(ref.removeprefix(REFERENCE_START)) != records["reference_sha256"]:
                raise ValueError(f"{target}/{arm}: reference differs from its preflight checksum")
            passages.add(original)
            references.add(ref)
            params, reserve = read_request(body, records["body_sha256"], original, prices)
            calls[arm] = body, params, reserve
        if len(passages) != 1 or len(references) != 4 or originals.intersection(passages):
            raise ValueError(f"{target}: expected one new target and four distinct corpora")
        originals.update(passages)
        groups[target] = {"original": passages.pop()}, calls
    return raw, groups


def write_packet(run, groups, *, grouped):
    key = {}
    sections = ["# Blinded comparison"]
    if grouped:
        sections.append("Rank or tie the candidates within each set before opening the key.")
    else:
        sections.append("Read all four passages before opening the key.")
    for target, candidates in groups.items():
        if grouped:
            sections.append(f"## Passage {target}")
        items = list(candidates.items())
        SystemRandom().shuffle(items)
        for source, text in items:
            label = secrets.token_hex(8)
            key[label] = {"target": target, "source": source} if grouped else source
            heading = "###" if grouped else "##"
            sections.append(f"{heading} Candidate {label}\n\n{text}")
    reading = run / "review" / "reading-copy.md"
    atomic(reading, "\n\n".join(sections) + "\n")
    atomic(run / "private" / "blind-key.json", json_text(key))
    archive = run / "private" / "author-review.zip"
    with ZipFile(archive, "x", compression=ZIP_DEFLATED) as packet:
        packet.write(reading, reading.name)
    archive.chmod(0o600)
    archive.rename(run / archive.name)


@click.command("rewrite-prepared")
@click.option("--workspace", type=click.Path(exists=True, file_okay=False, path_type=Path),
              help="Prepared inputs directory; defaults to the workspace for the selected run.")
@click.option("--ledger", type=click.Path(exists=True, dir_okay=False, path_type=Path),
              help="Existing spending ledger for the original two-request comparison.")
@click.option("--replication", is_flag=True, help="Use the prepared multi-passage replication.")
@click.option("--reference-selection", is_flag=True, help="Use the prepared reference comparison.")
@click.option("--max-usd",
              help="Estimated reservation ceiling. Required for an approved multi-passage run.")
@click.option("--approve", metavar="SHA256",
              help="Approve dispatch of these exact request bytes. Omit for offline preview.")
def prepared(workspace, ledger, replication, reference_selection, max_usd, approve):
    """Preview or run a frozen comparison from the local checkout."""
    if replication and reference_selection:
        raise click.UsageError("Choose only one prepared experiment")
    grouped = replication or reference_selection
    if reference_selection:
        read, default = read_reference_selection, REFERENCE_SELECTION
    elif replication:
        read, default = read_replication, REPLICATION
    else:
        read, default = read_prepared, WORKSPACE
    workspace = workspace or default
    run = workspace / "run"
    private = run / "private"
    try:
        if run.exists():
            raise ValueError(f"Run directory already exists; no replay: {run}")
        config = load_config(PLAN)["openai"]
        raw, groups = read(workspace, config["pricing_usd_per_million"])
        digest = sha(raw)
        if approve is not None and approve != digest:
            raise ValueError("Approval must match the SHA-256 of proposed-requests.json")
        total = sum(reserve for _, calls in groups.values() for _, _, reserve in calls.values())
        if grouped:
            if ledger is not None:
                raise ValueError("A multi-passage run uses its own new ledger in run/private")
            if approve is not None and max_usd is None:
                raise ValueError("Approve a spending ceiling with --max-usd")
            limit = usd(max_usd) if max_usd is not None else total
            ledger, ledger_limit = private / "spend.sqlite3", limit
        else:
            limit = usd(max_usd) if max_usd is not None else MAX_USD
            if not 0 < limit <= MAX_USD:
                raise ValueError("Choose a positive estimated spending limit of at most USD 1.84")
            ledger, ledger_limit = ledger or LEDGER, SHARED_LIMIT
        if total > limit:
            raise ValueError(f"Reservation USD {total} exceeds approved limit USD {limit}")
        if not grouped:
            uri = f"{ledger.resolve().as_uri()}?mode=ro"
            with closing(sqlite3.connect(uri, uri=True)) as db:
                spent, = db.execute(
                    "SELECT coalesce(sum(estimate_micro), 0) FROM api_attempts"
                ).fetchone()
            if Decimal(spent) / MICRO + total > ledger_limit:
                raise ValueError("The existing USD 3 spending ledger cannot reserve both requests")
        if approve is None:
            count = sum(len(calls) for _, calls in groups.values())
            click.echo(f"Offline preview: {count} requests; combined reservation USD {total}.")
            click.echo(f"proposed-requests.json SHA-256: {digest}")
            return
        if os.environ.get("OPENAI_LOG"):
            raise ValueError("Unset OPENAI_LOG before dispatching private requests")
        if not os.environ.get("OPENAI_API_KEY"):
            raise ValueError("Set OPENAI_API_KEY before dispatching prepared requests")
        run.mkdir(mode=0o700)
        backend = OpenAIResponses({**config, "max_usd": ledger_limit, "max_retries": 0}, ledger)
        atomic(private / "approval.json", json_text({
            "request_file_sha256": digest, "run_limit_usd": str(limit),
            "run_reservation_usd": str(total), "ledger_limit_usd": str(ledger_limit),
            "ledger": str(ledger.resolve()), "provider": backend.identity,
            "sdk_version": backend.sdk_version,
        }))
        if reference_selection:
            atomic(private / "reference-and-preflight.json",
                   (workspace / "reference-and-preflight.json").read_text("utf-8"))
        jobs = []
        candidates = {}
        for target, (witnesses, calls) in groups.items():
            candidates[target] = witnesses.copy()
            for arm, (body, params, _) in calls.items():
                folder = (private / target if grouped else private) / arm
                atomic(folder / "request.json", json_text(body))
                jobs.append((target, arm, folder, params))
        for target, arm, folder, params in jobs:
            save_response = partial(atomic, folder / "response.json")
            reply = backend.generate(*params, save_response=save_response)
            atomic(folder / "reply.json", json_text(asdict(reply)))
            if reply.finish_reason is not None or not reply.text.strip():
                raise ValueError(f"{target}/{arm}: response was incomplete or empty; no packet")
            candidates[target][arm] = reply.text
        write_packet(run, candidates, grouped=grouped)
    except (OSError, ValueError, KeyError, sqlite3.Error) as exc:
        raise click.ClickException(str(exc)) from None
    click.echo(f"Blind review packet: {run / 'author-review.zip'}")

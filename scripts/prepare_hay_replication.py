"""Archive the accepted Hay trial and prepare its four paired replications offline."""

import os
import sqlite3
from contextlib import closing
from pathlib import Path

from src.rewriting.document import Document
from src.rewriting.experiment import load_config
from src.rewriting.pipeline import atomic, json_text, parse_object
from src.rewriting.prepared import (
    ARMS,
    PLAN,
    REPLICATION,
    ROOT,
    WORKSPACE,
    read_request,
    target_input,
)
from src.rewriting.resources import sha

ARCHIVE = WORKSPACE / "baselines/v1"
MANUSCRIPT = ROOT / "hay-canterbury/baseline.md"
MANUSCRIPT_SHA = "b7b84e68877aa7b0be34ff7564023b55f7cf3573fb5da26e1e4b5cb6f7b531ab"
WINNER = "075cfc8aa2f48e52"
TARGETS = {
    "P1": ("philological evidence", ("p17",)),
    "P2": ("historical derivation", ("p56", "p57")),
    "P3": ("competing scholarly explanations", ("p119", "p120")),
    "P4": ("conclusion", ("p127", "p128")),
}


def load(path):
    return parse_object(path.read_text("utf-8"))


def archive():
    run = WORKSPACE / "run"
    private = run / "private"
    approval = load(private / "approval.json")
    key = load(private / "blind-key.json")
    prepared = WORKSPACE / "proposed-requests.json"
    if (key.get(WINNER) != "direct-imitation"
            or approval["request_file_sha256"] != sha(prepared.read_bytes())):
        raise ValueError("The accepted candidate or approved request bundle does not match")
    ledger = Path(approval["ledger"]).resolve()
    sources = {
        "proposed-requests.json": prepared,
        "authentic-reference.txt": WORKSPACE / "authentic-reference.txt",
        "reference-and-preflight.json": WORKSPACE / "reference-and-preflight.json",
        "reading-copy-preflight.md": WORKSPACE / "reading-copy-preflight.md",
        "approval.json": private / "approval.json",
        "blind-key.json": private / "blind-key.json",
        "author-review.zip": run / "author-review.zip",
        "pricing-plan.yaml": PLAN,
    }
    copies = {name: path.read_bytes() for name, path in sources.items()}
    requests = load(prepared)
    attempts = {}
    with closing(sqlite3.connect(f"{ledger.as_uri()}?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        for arm in ARMS:
            folder = private / arm
            if load(folder / "request.json") != requests[arm]:
                raise ValueError(f"{arm}: recorded request differs")
            reply = load(folder / "reply.json")
            text = reply["text"]
            matches = db.execute(
                "SELECT * FROM api_attempts WHERE request_sha = ? AND status = 'completed'",
                (sha(json_text(requests[arm])),),
            )
            for row in matches:
                detail = parse_object(row["detail"])
                if (detail["response_id"] == reply["response_id"]
                        and detail["output_sha256"] == sha(text)):
                    attempts[arm] = dict(row)
                    break
            else:
                raise ValueError(f"{arm}: matching completed spend record not found")
            for name in ("request.json", "response.json", "reply.json"):
                copies[f"{arm}/{name}"] = (folder / name).read_bytes()
            copies[f"{arm}/output.md"] = text.encode("utf-8")
    copies["api-attempts.json"] = json_text(attempts).encode("utf-8")
    copies["author-decision.json"] = json_text({
        "recorded_on": "2026-12-07", "preferred_candidate": WINNER,
        "preferred_condition": "direct-imitation",
        "decision": "First substantial author-approved positive example of Nathanification.",
        "review": "The author and reviewing assistant independently preferred it while blind.",
        "comparison_set": list(key.values()),
    }).encode("utf-8")

    ARCHIVE.mkdir(mode=0o700, parents=True)
    for name, content in copies.items():
        path = ARCHIVE / name
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as handle:
            handle.write(content)
    atomic(ARCHIVE / "manifest.json", json_text({
        "baseline": "hay-direct-imitation-v1",
        "sha256": {name: sha(content) for name, content in copies.items()},
    }))


def prepare():
    manifest_path = ARCHIVE / "manifest.json"
    manifest = load(manifest_path)
    for name, digest in manifest["sha256"].items():
        if sha((ARCHIVE / name).read_bytes()) != digest:
            raise ValueError(f"Archived baseline checksum mismatch: {name}")
    if sha(MANUSCRIPT.read_bytes()) != MANUSCRIPT_SHA:
        raise ValueError("The local manuscript does not match the pinned witness")
    document = Document.read(MANUSCRIPT, flexible=True, pandoc=True, abstract=True)
    blocks = {block.id: block for block in document.blocks}
    frozen = load(ARCHIVE / "proposed-requests.json")
    opening = target_input("\n\n".join(blocks[key].original for key in ("p6", "p8")))
    reference = (ARCHIVE / "authentic-reference.txt").read_text("utf-8").removesuffix("\n")
    prefix = f"<authentic-reference>\n{reference}\n</authentic-reference>\n\n"
    if (frozen["direct-imitation"]["input"] != prefix + opening
            or frozen["ordinary-edit"]["input"] != opening):
        raise ValueError("Frozen request framing or corpus differs from the archived baseline")
    prefixes = {"direct-imitation": prefix, "ordinary-edit": ""}
    prices = load_config(PLAN)["openai"]["pricing_usd_per_million"]
    requests, preflight = {}, {}
    for target, (function, ids) in TARGETS.items():
        selected = [blocks[key] for key in ids]
        if any(document.text[a.end:b.start].strip() for a, b in zip(selected, selected[1:])):
            raise ValueError(f"{target}: noncontiguous body text")
        original = "\n\n".join(block.original for block in selected)
        requests[target], estimates = {}, {}
        for arm in ARMS:
            body = {**frozen[arm], "input": prefixes[arm] + target_input(original)}
            digest = sha(json_text(body))
            _, reserve = read_request(body, digest, original, prices)
            requests[target][arm] = body
            estimates[arm] = {"body_sha256": digest, "reservation_usd": str(reserve)}
        preflight[target] = {
            "function": function, "blocks": ids, "words": len(original.split()),
            "original_sha256": sha(original), "requests": estimates,
        }
    REPLICATION.mkdir(mode=0o700)
    atomic(REPLICATION / "proposed-requests.json", json_text(requests))
    atomic(REPLICATION / "reference-and-preflight.json", json_text({
        "protocol": "hay-direct-imitation-replication-v1", "baseline": manifest["baseline"],
        "baseline_manifest_sha256": sha(manifest_path.read_bytes()),
        "manuscript_sha256": MANUSCRIPT_SHA, "targets": preflight,
    }))
    print(f"Prepared {REPLICATION / 'proposed-requests.json'} (not sent)")


if __name__ == "__main__":
    if not ARCHIVE.exists():
        archive()
    prepare()

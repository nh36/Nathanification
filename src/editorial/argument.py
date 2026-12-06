"""Validate edition-bound, human-readable argument maps."""

from hashlib import sha256
from pathlib import Path
import re

import yaml


KINDS = {"question", "claim", "hypothesis", "evidence", "warrant", "limitation"}
STATUSES = {"posed", "reported", "observed", "argued", "conditional", "unresolved", "rejected"}
RELATIONS = {"motivates", "supports", "challenges", "qualifies", "requires", "predicts"}
PROVENANCE = {"explicit", "reviewer_inference"}


class _UniqueKeyLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        result = super().construct_mapping(node, deep=deep)
        if len(result) != len(node.value):
            raise ValueError(f"Duplicate YAML key at line {node.start_mark.line + 1}")
        return result


def _text(record, key):
    value = record[key]
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be nonempty text")
    return value


def _check_fields(record, fields, label):
    if set(record) - fields:
        raise ValueError(f"Unexpected fields in {label}; quote text containing commas")


def validate_map(path: Path, source_path: Path | None = None) -> dict:
    """Check record shape, graph references and optional source integrity."""
    try:
        record = yaml.load(path.read_text(encoding="utf-8"), Loader=_UniqueKeyLoader)
        return _validate(record, source_path)
    except (AttributeError, KeyError, TypeError, yaml.YAMLError) as exc:
        raise ValueError(f"Invalid argument map: {exc}") from exc


def _validate(record: dict, source_path: Path | None) -> dict:
    if type(record["version"]) is not int or record["version"] != 1:
        raise ValueError("Unsupported argument map version")
    review_fields = {"method", "reviewer", "state"}
    _check_fields(record["review"], review_fields, "review")
    for field in sorted(review_fields):
        _text(record["review"], field)
    source = record["source"]
    for field in ("id", "title", "authors", "genre", "venue", "edition"):
        _text(source, field)
    locator = source["locator"]
    if locator not in {"lines", "pages"}:
        raise ValueError("Source locator must be lines or pages")
    if not re.fullmatch(r"[a-f0-9]{64}", source["sha256"]):
        raise ValueError("Source sha256 must identify the exact edition")
    lines = None
    if source_path is not None:
        raw = source_path.read_bytes()
        if sha256(raw).hexdigest() != source["sha256"]:
            raise ValueError("Source SHA-256 differs from the mapped edition")
        if locator == "lines":
            lines = raw.decode("utf-8-sig").splitlines()

    anchors = record["anchors"]
    for name, anchor in anchors.items():
        _check_fields(anchor, {locator, "cue"}, f"anchor {name}")
        first, last = anchor[locator]
        if type(first) is not int or type(last) is not int or first < 1 or last < first:
            raise ValueError(f"Invalid {locator} range in anchor {name}")
        cue = _text(anchor, "cue")
        if lines is not None and (
            last > len(lines) or _normalize(cue) not in _normalize(" ".join(lines[first - 1:last]))
        ):
            raise ValueError(f"Source cue missing at {locator} {first}–{last} ({name})")

    nodes = record["nodes"]
    if not nodes or not record["steps"] or not record["sequence"]:
        raise ValueError("A map needs nodes, reasoning steps and a reading sequence")

    def require_ids(ids, collection, label):
        if not isinstance(ids, list) or not ids or any(item not in collection for item in ids):
            raise ValueError(f"{label} must list valid IDs")

    for name, node in nodes.items():
        _check_fields(
            node, {"kind", "status", "statement", "attribution", "anchors"}, f"node {name}"
        )
        if node["kind"] not in KINDS or node["status"] not in STATUSES:
            raise ValueError(f"Unsupported kind or status for node {name}")
        for field in ("statement", "attribution"):
            _text(node, field)
        require_ids(node["anchors"], anchors, f"node {name} anchors")

    step_ids = set()
    for step in record["steps"]:
        step_id = _text(step, "id")
        _check_fields(
            step, {"id", "premises", "target", "relation", "reading", "reasoning", "anchors"},
            f"step {step_id}",
        )
        if step_id in step_ids:
            raise ValueError(f"Duplicate step ID {step_id}")
        step_ids.add(step_id)
        require_ids(step["premises"], nodes, f"step {step_id} premises")
        if step["target"] not in nodes or step["target"] in step["premises"]:
            raise ValueError(f"Invalid target for step {step_id}")
        if step["relation"] not in RELATIONS or step["reading"] not in PROVENANCE:
            raise ValueError(f"Unsupported relation or provenance for step {step_id}")
        _text(step, "reasoning")
        require_ids(step["anchors"], anchors, f"step {step_id} anchors")

    for position, move in enumerate(record["sequence"], 1):
        _check_fields(move, {"function", "anchors", "nodes"}, f"sequence move {position}")
        _text(move, "function")
        require_ids(move["anchors"], anchors, "sequence anchors")
        require_ids(move["nodes"], nodes, "sequence nodes")

    for field in ("opening", "ending"):
        require_ids(record[field]["anchors"], anchors, f"{field} anchors")
        require_ids(record[field]["nodes"], nodes, f"{field} nodes")
    _text(record, "opening_to_ending")
    return record


def _normalize(text: str) -> str:
    return " ".join(text.split())

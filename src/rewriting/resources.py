"""Retrieve short, edition-pinned local examples and matched analysis."""

import hashlib
from pathlib import Path

from pypdf import PdfReader

from ..editorial.argument import validate_map
from ..editorial.precedents import retrieve


def sha(data: bytes | str) -> str:
    return hashlib.sha256(data.encode() if isinstance(data, str) else data).hexdigest()


def prepare_resources(
    root: Path, entries: list[dict], functions: list[str], excluded: set[str], limit: int,
    *, include_pool: bool = False,
) -> dict:
    """Rank a curated excerpt pool by exact editorial functions, without semantic guessing."""
    pool = [entry for entry in entries if not (
        {entry["work"], entry.get("family", entry["work"])} & excluded
    )]
    general = [entry for entry in pool if entry.get("general")][:limit]
    ranked = [
        (len(set(entry["functions"]) & set(functions)), entry) for entry in pool
    ]
    ranked.sort(key=lambda pair: -pair[0])
    targeted = [entry for score, entry in ranked if score][:limit]
    library = root / "editorial/precedents.yaml"
    index = {r["id"]: r for tag in functions for r in retrieve(library, tag, excluded)}

    def read(entry: dict) -> dict:
        path = root / entry["path"]
        record = validate_map(root / "editorial/maps" / f'{entry["work"]}.yaml', path)
        source = record["source"]
        page = PdfReader(path).pages[entry["pdf_page"] - 1]
        text = " ".join(page.extract_text().split())
        start, stop = entry["start"], entry["stop"]
        if text.count(start) != 1 or stop not in text.split(start)[1]:
            raise ValueError(f"{entry['work']}: excerpt cues did not resolve on the pinned page")
        excerpt = start + text.split(start)[1].split(stop)[0]
        if not 80 <= len(excerpt) <= 1800:
            raise ValueError(f"{entry['work']}: excerpt exceeds size limits or is incomplete")
        return {"work": entry["work"], "edition_sha256": source["sha256"],
                "locus": entry["locus"], "text": excerpt, "sha256": sha(excerpt)}

    def analyses(entry: dict) -> list[dict]:
        result = []
        for identifier in entry["precedents"]:
            r = index.get(identifier)
            if r is None or r["work"] != entry["work"]:
                raise ValueError(f"Precedent {identifier!r} is not aligned with the example")
            result.append({k: r[k] for k in
                           ("id", "move", "preserve", "anchors", "reading", "review_state")})
        return result

    result = {
        "general": [read(entry) for entry in general],
        "targeted": [read(entry) for entry in targeted],
        "analysis": [
            {"work": entry["work"], "v1": analyses(entry), "v2": entry["v2"]}
            for entry in targeted
        ],
    }
    if include_pool:
        result["pool"] = [
            {
                "functions": entry["functions"], "example": read(entry),
                "analysis": {"work": entry["work"], "v1": analyses(entry), "v2": entry["v2"]},
            }
            for score, entry in ranked if score
        ]
    return result

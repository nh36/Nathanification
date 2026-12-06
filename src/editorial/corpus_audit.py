"""Read-only inventory of corpus and profile artifacts."""

import json
from collections import Counter
from hashlib import sha256
from pathlib import Path


CURATED = (
    "documents", "documents_chinese", "documents_french", "all_documents", "corpus_unified"
)


def _digest(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _rows(path: Path) -> list:
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def _snapshot(path: Path) -> dict:
    if not path.is_file():
        return {"available": False}
    return {"available": True, "sha256": _digest(path)}


def _differing_fields(actual: object, saved: object, path: str = "") -> list[str]:
    if isinstance(actual, dict) and isinstance(saved, dict):
        differences = []
        for key in sorted(actual.keys() | saved.keys()):
            child_path = f"{path}/{key.replace('~', '~0').replace('/', '~1')}"
            if key in actual and key in saved:
                differences.extend(_differing_fields(actual[key], saved[key], child_path))
            else:
                differences.append(child_path)
        return differences
    return [path] if actual != saved else []


def audit(root: Path, replay: bool = False) -> dict:
    curated = {}
    identity = {}
    for name in CURATED:
        path = root / "data" / "curated" / f"{name}.jsonl"
        summary = curated[name] = _snapshot(path)
        if not summary["available"]:
            continue
        rows = _rows(path)
        ids = Counter(row["id"] for row in rows)
        text_keys = [sha256(row["text"].encode("utf-8")).hexdigest() for row in rows]
        identity[name] = [(row["id"], text, row.get("language")) for row, text in zip(rows, text_keys)]
        summary.update(
            documents=len(rows),
            recorded_words=sum(row["word_count"] for row in rows),
            languages=dict(Counter(row.get("language") for row in rows)),
            genres=dict(Counter(row.get("genre") for row in rows)),
            duplicate_id_rows=len(rows) - len(ids),
            duplicate_exact_text_rows=len(rows) - len(set(text_keys)),
            without_source_file=sum(not row.get("source_file") for row in rows),
            audience=dict(Counter(row["audience"] for row in rows if "audience" in row)),
        )

    combined = identity.get("all_documents")
    unified = identity.get("corpus_unified")
    comparison = None
    if combined is not None and unified is not None:
        same = [row[:2] for row in combined] == [row[:2] for row in unified]
        comparison = {
            "same_ordered_ids_and_texts": same,
            "changed_language_labels": sum(a[2] != b[2] for a, b in zip(combined, unified))
            if same else None,
        }

    paths = (
        "data/curated/curation_report.json", "data/processed/metadata.json",
        "data/processed/documents.jsonl", "data/processed/texts.jsonl",
        "data/processed/paragraphs.jsonl", "data/processed/sentences.jsonl",
    )
    inputs = {path: _snapshot(root / path) for path in paths}
    for path in ("data/curated/curation_report.json", "data/processed/metadata.json"):
        if inputs[path]["available"]:
            metadata = json.loads((root / path).read_text(encoding="utf-8"))
            inputs[path]["reported_metadata"] = metadata.get("summary", metadata)
    profiles = {
        path.name: _snapshot(path) for path in sorted((root / "style_profile").glob("*.json"))
    }
    result = {
        "version": 1, "curated": curated, "combined_vs_unified": comparison,
        "inputs": inputs, "profiles": profiles,
    }
    if replay:
        result["profile_replay"] = _replay(root, identity)
    return result


def _replay(root: Path, identity: dict) -> dict:
    # Historical analyzers print progress. Keep stdout reserved for the CLI's JSON.
    from contextlib import redirect_stdout
    import sys

    from ..rules.transliteration_guide import TransliterationAnalyzer
    from ..scoring.rich_stylometrics import RichStyleAnalyzer

    results = {}
    for name in ("documents", "all_documents", "corpus_unified"):
        if name not in identity:
            continue
        path = root / "data" / "curated" / f"{name}.jsonl"
        transliteration = TransliterationAnalyzer()
        with redirect_stdout(sys.stderr):
            rich = RichStyleAnalyzer().analyze_corpus(path)
            transliteration.analyze_corpus(path)
        guide = transliteration.generate_report()
        actual = {"rich_stylometrics": rich, "transliteration_guide": guide}
        differences = {}
        for profile, value in actual.items():
            saved = root / "style_profile" / f"{profile}.json"
            differences[profile] = (
                _differing_fields(
                    json.loads(json.dumps(value)), json.loads(saved.read_text(encoding="utf-8"))
                )
                if saved.is_file() else None
            )
        results[name] = {
            "matches_saved_profiles": {
                profile: (not fields if fields is not None else None)
                for profile, fields in differences.items()
            },
            "differing_profile_fields": differences,
            "rich_documents": rich["document_count"],
            "rich_tokens": rich["total_words"],
            "rich_mean_document_sentence_length": rich["syntactic"]["avg_sentence_length"],
        }
    return results

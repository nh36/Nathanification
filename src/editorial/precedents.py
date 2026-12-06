"""Retrieve close-reading precedents by scholarly function and source location."""

import argparse
import json
from pathlib import Path

import yaml

from .argument import validate_map


def retrieve(
    library: Path, function: str, excluded: set[str] | frozenset[str] = frozenset()
) -> list[dict]:
    """Resolve references against edition-bound maps, in library order."""
    index = yaml.safe_load(library.read_text(encoding="utf-8"))
    functions = index["functions"]
    if function not in functions:
        raise ValueError(f"Unknown function {function!r}. Choose from {', '.join(functions)}")
    maps = {}
    seen = set()
    results = []
    for entry in index["precedents"]:
        identifier, work, labels = entry["id"], entry["work"], entry["functions"]
        if identifier in seen or not labels or set(labels) - set(functions):
            raise ValueError(f"Duplicate ID or invalid functions for {identifier}")
        seen.add(identifier)
        if work in excluded or function not in labels:
            continue
        if work not in maps:
            maps[work] = validate_map(library.parent / "maps" / f"{work}.yaml")
            if maps[work]["source"]["id"] != work:
                raise ValueError(f"Map source ID differs from {work}")
        record = maps[work]
        if ("step" in entry) == ("passage" in entry):
            raise ValueError(f"{identifier} must reference one reasoning step or passage")
        result = {
            **entry,
            "source": record["source"],
            "review_state": record["review"]["state"],
        }
        if "passage" in entry:
            anchor = record["anchors"].get(entry["passage"])
            if anchor is None:
                raise ValueError(f"Missing passage anchor for {identifier}")
            result.update(reading="reviewer_inference", anchors=[anchor])
        else:
            step = next((step for step in record["steps"] if step["id"] == entry["step"]), None)
            if step is None:
                raise ValueError(f"Missing reasoning step for {identifier}")
            result.update(
                reading=step["reading"],
                reasoning=step["reasoning"],
                anchors=[record["anchors"][anchor] for anchor in step["anchors"]],
            )
        results.append(result)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("function")
    parser.add_argument("--exclude-work", action="append", default=[])
    parser.add_argument("--library", type=Path, default=Path("editorial/precedents.yaml"))
    args = parser.parse_args()
    try:
        results = retrieve(args.library, args.function, set(args.exclude_work))
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

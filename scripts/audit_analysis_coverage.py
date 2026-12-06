"""Generate a dimension-level inventory without promoting map structure to close reading."""

import argparse
import csv
from pathlib import Path

import yaml

DIMENSIONS = (
    "edition", "contribution", "inference", "exposition", "passages", "evidence",
    "scholarship", "confidence", "opening_close", "apparatus", "paragraphs",
    "sentences", "retrieval", "connections",
)


def inventory(editorial):
    def read(path):
        return yaml.safe_load((editorial / path).read_text(encoding="utf-8"))

    with (editorial / "catalog/coverage.tsv").open(encoding="utf-8") as file:
        catalog = {
            row["map"]: row for row in csv.DictReader(file, delimiter="\t") if row["map"]
        }
    indexed = {item["work"] for item in read("precedents.yaml")["precedents"]}
    audit = read("dimension-reviews.yaml")
    reviews, holdouts = audit["reviews"], set(audit["holdouts"])
    maps = sorted((editorial / "maps").glob("*.yaml"))
    known = {path.stem for path in maps}
    if (set(reviews) | holdouts | indexed | set(catalog)) - known or indexed & holdouts:
        raise ValueError("Unknown map or holdout leaked into the precedent index")

    for path in maps:
        identifier = path.stem
        record = read(path.relative_to(editorial))
        row = catalog.get(identifier, {})
        findings = reviews.get(identifier, {})
        observed = set(findings.get("dimensions", ()))
        if observed - set(DIMENSIONS) or (observed and not findings.get("reading")):
            raise ValueError(f"Unknown dimension or missing reading: {identifier}")
        nodes = record["nodes"].values()
        status = dict.fromkeys(DIMENSIONS, "unassessed")
        status.update(
            edition="documented", contribution="mapped", inference="mapped",
            exposition="mapped", opening_close="mapped", passages="anchored",
        )
        if any(node["kind"] == "evidence" for node in nodes):
            status["evidence"] = "mapped"
        if any(node["status"] == "reported" for node in nodes):
            status["scholarship"] = "indicated"
        if any(node["status"] in {"conditional", "unresolved", "rejected"} for node in nodes):
            status["confidence"] = "indicated"
        if identifier in holdouts:
            status["retrieval"] = "held out"
        elif identifier in indexed:
            status["retrieval"] = "indexed"
        status.update(dict.fromkeys(observed, "reviewed"))
        yield [
            identifier, row.get("work_id", ""), row.get("source_state", ""), *status.values(),
            "targeted review" if observed else "map baseline", findings.get("reading", ""),
        ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--editorial", type=Path, default=Path("editorial"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_ALL)
        writer.writerow(
            ("map", "work_id", "registered_source_state", *DIMENSIONS, "stage", "reading")
        )
        writer.writerows(inventory(args.editorial))


if __name__ == "__main__":
    main()

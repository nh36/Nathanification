import csv
from pathlib import Path

import yaml

from scripts.audit_analysis_coverage import DIMENSIONS, inventory


def test_dimension_report_is_current_and_does_not_infer_prose_review():
    editorial = Path("editorial")
    with (editorial / "dimension-coverage.tsv").open(encoding="utf-8") as file:
        header, *tracked = csv.reader(file, delimiter="\t")
    generated = list(inventory(editorial))
    assert tracked == generated
    rows = {row[0]: dict(zip(header, row, strict=True)) for row in generated}

    audit = yaml.safe_load((editorial / "dimension-reviews.yaml").read_text(encoding="utf-8"))
    assert all(rows[identifier]["retrieval"] == "held out" for identifier in audit["holdouts"])
    for identifier, row in rows.items():
        reviewed = {dimension for dimension in DIMENSIONS if row[dimension] == "reviewed"}
        assert reviewed == set(audit["reviews"].get(identifier, {}).get("dimensions", ()))
        assert bool(row["reading"]) == bool(reviewed)

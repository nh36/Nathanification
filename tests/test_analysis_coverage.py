import csv
import shutil
from pathlib import Path

import pytest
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


def test_completion_cannot_survive_repinning(tmp_path):
    editorial = tmp_path / "editorial"
    shutil.copytree("editorial", editorial)
    audit = yaml.safe_load((editorial / "dimension-reviews.yaml").read_text(encoding="utf-8"))
    identifier = next(key for key, review in audit["reviews"].items() if "completion" in review)
    path = editorial / "maps" / f"{identifier}.yaml"
    record = yaml.safe_load(path.read_text(encoding="utf-8"))
    record["source"]["sha256"] = "0" * 64
    path.write_text(yaml.safe_dump(record, allow_unicode=True), encoding="utf-8")

    with pytest.raises(ValueError, match=f"stale completion judgment: {identifier}"):
        list(inventory(editorial))

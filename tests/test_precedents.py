"""Validate the public precedent library and held-out work exclusions."""

from pathlib import Path

import pytest
import yaml

from src.editorial.precedents import retrieve

LIBRARY = Path(__file__).resolve().parents[1] / "editorial" / "precedents.yaml"


def test_public_precedent_references_resolve():
    index = yaml.safe_load(LIBRARY.read_text(encoding="utf-8"))
    entries = {
        row["id"]: row
        for function in index["functions"]
        for row in retrieve(LIBRARY, function)
    }
    assert set(entries) == {row["id"] for row in index["precedents"]}
    for row in entries.values():
        assert row["source"]["id"] == row["work"]
        assert row["anchors"]
        assert row["reading"] in {"explicit", "reviewer_inference"}


def test_exclude_work_from_precedents():
    function = "relative-chronology"
    excluded = {"hill-2014-dempsey"}
    all_results = retrieve(LIBRARY, function)
    assert any(row["work"] in excluded for row in all_results)
    assert retrieve(LIBRARY, function, excluded) == [
        row for row in all_results if row["work"] not in excluded
    ]


def test_passage_retrieval_resolves_a_locator_without_a_reasoning_step():
    result, = (
        entry for entry in retrieve(LIBRARY, "allocate-evidential-weight")
        if entry["id"] == "completeness-not-diagnosis"
    )
    assert result["work"] == "hill-2022-accusative"
    assert result["anchors"][0]["pages"] == [302, 303]
    assert "step" not in result and "reasoning" not in result


def test_passage_retrieval_rejects_unknown_locators(tmp_path):
    (tmp_path / "maps").symlink_to(LIBRARY.parent / "maps", target_is_directory=True)
    library = tmp_path / "precedents.yaml"
    index = yaml.safe_load(LIBRARY.read_text(encoding="utf-8"))
    entry = next(row for row in index["precedents"] if "passage" in row)
    entry["passage"] = "missing"
    library.write_text(yaml.safe_dump(index), encoding="utf-8")
    with pytest.raises(ValueError, match="Missing passage anchor"):
        retrieve(library, entry["functions"][0])

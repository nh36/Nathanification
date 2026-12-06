"""Validate the public precedent library and held-out work exclusions."""

from pathlib import Path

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

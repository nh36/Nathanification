"""Regression tests for the document-level source and review tools."""

from hashlib import sha256
from pathlib import Path

import pytest

from src.editorial.architecture import inventory
from src.editorial.argument import validate_map


MAPS = Path(__file__).resolve().parents[1] / "editorial" / "maps"


def test_inventory_uses_markdown_structure_and_real_note_references(tmp_path):
    source = tmp_path / "draft.md"
    source.write_text(
        "---\ntitle: Study\n---\n\n"
        "First\n=====\n\n"
        "## Child\n\n"
        "An example.[^main] `[^code]` \\[^escaped]\n\n"
        "| Form | Gloss |\n| --- | --- |\n| x[^table] | y |\n\n"
        ": Caption\n\n"
        "[^main]: First note.\n\n    Second paragraph.\n\n"
        "[^table]: Table note.\n\n"
        "```\n[^fake]: Fenced text.\n# Also fenced\n```\n\n"
        "# Next\n\nActual body.\n\n## Subsection\n",
        encoding="utf-8",
    )

    result = inventory(source)

    assert result["front_matter"] == [1, 3]
    assert [section["title"] for section in result["sections"]] == [
        "First", "Child", "Next", "Subsection",
    ]
    assert result["empty_parents"] == [5]
    assert result["sections"][0]["lines"] == [5, 28]
    assert result["sections"][1]["parent"] == 5
    assert result["notes"] == [
        {"id": "main", "lines": [18, 20]},
        {"id": "table", "lines": [22, 22]},
    ]
    assert result["note_references"] == {"main": [[10, 10]], "table": [[14, 14]]}
    assert [block["kind"] for block in result["blocks"]] == [
        "paragraph", "table", "caption", "code", "paragraph",
    ]


@pytest.mark.parametrize("record", sorted(MAPS.glob("*.yaml")), ids=lambda path: path.stem)
def test_supplied_map_references_resolve(record):
    validate_map(record)


def test_source_check_distinguishes_edition_mismatch_from_cue_mismatch(tmp_path):
    record = (MAPS / "hay-canterbury.yaml").read_text(encoding="utf-8")
    source = tmp_path / "draft.md"
    source.write_text("A different edition.\n", encoding="utf-8")
    candidate = tmp_path / "map.yaml"
    candidate.write_text(record, encoding="utf-8")

    with pytest.raises(ValueError, match="SHA-256 differs"):
        validate_map(candidate, source)

    digest = sha256(source.read_bytes()).hexdigest()
    candidate.write_text(
        record.replace("6acea75f48512efc357a1d4d85e314f8867644744eed04e5d478ca8fb6df98bb", digest),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Source cue missing"):
        validate_map(candidate, source)


def test_map_rejects_duplicate_yaml_keys(tmp_path):
    candidate = tmp_path / "map.yaml"
    candidate.write_text("version: 1\nversion: 1\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Duplicate YAML key"):
        validate_map(candidate)


def test_map_rejects_unquoted_comma_in_flow_cue(tmp_path):
    record = (MAPS / "hay-canterbury.yaml").read_text(encoding="utf-8")
    original = (
        "  orders:\n    lines:\n    - 28\n    - 56\n"
        "    cue: Did West Germanic gemination precede or follow the loss of final"
    )
    candidate = tmp_path / "map.yaml"
    expected = "Gemination, loss, and chronology"
    for cue in (f'"{expected}"', expected):
        candidate.write_text(
            record.replace(original, f"  orders: {{lines: [28, 56], cue: {cue}}}"),
            encoding="utf-8",
        )
        if cue.startswith('"'):
            assert validate_map(candidate)["anchors"]["orders"]["cue"] == expected
        else:
            with pytest.raises(ValueError, match="Unexpected fields in anchor orders"):
                validate_map(candidate)

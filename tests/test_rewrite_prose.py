import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from src.rewriting.backend import Reply
from src.rewriting.document import Document
from src.rewriting.experiment import execute, package_review
from src.rewriting.prose import review


def test_recognize_adjacent_unescaped_reconstructions_and_emphasis():
    text = r"The *later reflex* reflects *mər or *mən; compare \*C.mə[r],¹ and *mjun*."
    [block] = Document.prepare(text, flexible=True).blocks
    assert list(block.spans.values()) == [
        "*later reflex*", "*mər", "*mən", r"\*C.mə[r]", "¹", "*mjun*",
    ]
    revised = text.replace("*mər or *mən", "*mən or *mər")
    assert block.normalize_revision(revised, masked=False) == revised
    with pytest.raises(ValueError, match="detached"):
        block.normalize_revision(revised.replace("¹", "").replace("*mən", "*mən,¹"), masked=False)


def test_reorder_citation_with_claim_in_natural_and_masked_prose():
    original = ("Jones (2010: 5) reconstructs *ber; Smith (2011: 7) reconstructs *bar.")
    revised = ("Smith (2011: 7) reconstructs *bar; Jones (2010: 5) reconstructs *ber.")
    [block] = Document.prepare(original, flexible=True).blocks
    assert block.normalize_revision(revised, masked=False) == revised
    assert block.normalize_revision(
        "⟦P3⟧ reconstructs ⟦P4⟧; ⟦P1⟧ reconstructs ⟦P2⟧.", masked=True
    ) == revised
    bad = revised.replace("*ber", "*bor")
    with pytest.raises(ValueError, match="changed"):
        block.normalize_revision(bad, masked=False)


def test_review_rejects_unanchored_defect_or_contradictory_verdict():
    issue = {
        "original": "could", "revised": "must", "discrepancy": "Uncertainty is removed.",
        "certainty": "established", "repairable": True,
    }
    assert review(json.dumps({"verdict": "fail", "issues": [issue]}), "could", "must")[
        "verdict"
    ] == "fail"
    assert "format_error" in review(
        json.dumps({"verdict": "fail", "issues": [issue]}), "could", "would"
    )
    assert "format_error" in review(
        json.dumps({"verdict": "uncertain", "issues": [issue]}), "could", "must"
    )


def test_document_context_marks_only_requested_targets():
    original = "# Title\n\nFirst paragraph.\n\n| a | b |\n\nSecond paragraph.\n\n## Notes\n"
    document = Document.prepare(original, flexible=True)
    sections = document.context({"p4"})
    assert [item["text"] for item in sections if item["role"] == "target"] == ["Second paragraph."]
    assert any("| a | b |" in item["text"] for item in sections if item["role"] == "read-only")
    assert document.render({"p4": "A revised paragraph."}) == original.replace(
        "Second paragraph.", "A revised paragraph."
    )


class ProseBackend:
    identity = "test-local"
    kind = "mock"

    def __init__(self, repair_succeeds=True):
        self.repair_succeeds = repair_succeeds
        self.requests = []

    def generate(self, model, settings, system, payload):
        data = json.loads(payload)
        self.requests.append(data)
        if "issues" in data:
            text = "The authors report that the findings support the claim."
            if not self.repair_succeeds:
                text = data["editable"]
        elif "revised" in data:
            if system.startswith("Independently compare") and "authors reports" in data["revised"]:
                text = json.dumps({"verdict": "fail", "issues": [{
                    "original": "authors say", "revised": "authors reports",
                    "discrepancy": "The plural subject requires a plural verb.",
                    "certainty": "established", "repairable": True,
                }]})
            else:
                text = '{"verdict":"pass","issues":[]}'
        else:
            text = "The authors reports that the findings support the claim."
        return Reply(text, model, {})


@pytest.mark.parametrize("repaired", [True, False])
def test_bounded_repair_reverified_with_read_only_context(tmp_path, repaired):
    path = tmp_path / "draft.md"
    original = (
        "# Heading\n\nThe authors say that the findings support the claim.\n\n"
        "> Locked example.\n\n## Notes\n\n1. This is not conclusive.\n"
    )
    path.write_text(original)
    config = {"version": 2, "model": "test", "settings": {}, "targets": ["p2"]}
    backend = ProseBackend(repaired)
    folder, [row] = execute(path, config, tmp_path / "runs", backend, ("A",), 1)
    assert len(backend.requests) == 6
    assert all(any("Locked example." in item["text"] and item["role"] == "read-only"
                   for item in req["section"]) for req in backend.requests)
    assert not any("preferences" in req for req in backend.requests)
    assert row["released"] == row["changed"] == repaired
    assert row["targets"]["p2"]["outcome"] == ("repaired" if repaired else "restored")
    copy = folder / "private/A-01/output.md"
    expected = original.replace("authors say", "authors report") if repaired else original
    assert copy.read_text() == expected


def test_package_deduplicates_and_separates_diffs_from_reading_copy(tmp_path):
    from src.rewriting.resources import sha

    sessions = []
    for i in range(2):
        folder = tmp_path / f"session{i}"
        sessions.append(folder)
        run = folder / "private/A-01"
        run.mkdir(parents=True)
        (run.parent / "input.md").write_text("Baseline.")
        (run / "output.md").write_text("Revised.")
        row = {"id": "A-01", "kind": "model", "released": True, "changed": True,
               "output_sha256": sha("Revised.")}
        (run.parent / "results.json").write_text(json.dumps([row]))
    packet = tmp_path / "packet"
    package_review(packet, sessions)
    key = json.loads((packet / "private/blind-key.json").read_text())
    assert len(key) == 1 and len(next(iter(key.values()))) == 2
    with ZipFile(packet / "author-review.zip") as archive:
        assert len([n for n in archive.namelist() if n.startswith("diffs/")]) == 1
        assert Path("baseline.md").as_posix() in archive.namelist()
        assert not any("private" in name for name in archive.namelist())


def test_section_generation_accepts_plain_paragraphs_and_rejects_wrong_count(tmp_path):
    class SectionBackend(ProseBackend):
        def __init__(self, two_paragraphs):
            super().__init__()
            self.two_paragraphs = two_paragraphs

        def generate(self, model, settings, system, payload):
            request = json.loads(payload)
            if "order" not in request:
                return super().generate(model, settings, system, payload)
            self.requests.append(request)
            output = "A sharper result."
            if self.two_paragraphs:
                output += "\n\nA direct consequence."
            return Reply(output, model, {})

    path = tmp_path / "draft.md"
    path.write_text("The result.\n\n> Read-only.\n\nThe consequence.\n")
    plan = {"version": 2, "model": "test", "settings": {}, "granularity": "section"}
    valid = SectionBackend(True)
    folder, [row] = execute(path, plan, tmp_path / "valid", valid, ("A",), 1)
    assert row["changed"] and valid.requests[0]["order"] == ["p1", "p3"]
    assert (folder / "private/A-01/output.md").read_text() == (
        "A sharper result.\n\n> Read-only.\n\nA direct consequence.\n"
    )
    invalid = SectionBackend(False)
    _, [row] = execute(path, plan, tmp_path / "invalid", invalid, ("A",), 1)
    assert not row["changed"] and not row["released"]
    assert len(invalid.requests) == 1


@pytest.mark.parametrize("echo", ["> Exact locked display.", "> Changed locked display."])
def test_only_a_verbatim_echo_of_following_apparatus_is_discarded(tmp_path, echo):
    class EchoBackend(ProseBackend):
        def generate(self, model, settings, system, payload):
            if "order" in json.loads(payload):
                return Reply("Compare the following:\n\n" + echo, model, {})
            return super().generate(model, settings, system, payload)

    path = tmp_path / "draft.md"
    path.write_text("Consider this:\n\n> Exact locked display.\n\nNext paragraph.\n")
    plan = {"version": 2, "model": "test", "settings": {}, "targets": ["p1"]}
    _, [row] = execute(path, plan, tmp_path / "runs", EchoBackend(), ("A",), 1)
    if "Exact" in echo:
        assert row["changed"] and row["targets"]["p1"]["trimmed_read_only_echo"]
    else:
        assert not row["released"]
        assert row["targets"]["p1"]["generation"] == "invalid"

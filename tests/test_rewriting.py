import json
from pathlib import Path

import pytest

from src.rewriting.backend import LocalChat, Reply
from src.rewriting.document import Document
from src.rewriting.experiment import diff, execute, record_feedback
from src.rewriting.pipeline import parse_object

BASELINE = """# Header

The comparison shows that *mjun* and \\*mə[r] differ (Author 2020: 12).

Beijing uən²; Fuzhou muɔŋ².

蚊，俗蟁。

## Notes

1. This is expressly uncertain.
"""


def test_document_locks_and_round_trip():
    text = BASELINE.replace("\n", "\r\n")
    doc = Document.prepare(text, [r"^Beijing "])
    assert len(doc.blocks) == 1
    block = doc.blocks[0]
    assert list(block.spans.values()) == ["*mjun*", "\\*mə[r]", "(Author 2020: 12)"]
    assert doc.reconstruct({block.id: block.masked}) == text
    revision = block.masked.replace("The comparison shows that ", "")
    assert doc.reconstruct({block.id: revision}) == text.replace("The comparison shows that ", "")
    for broken in (revision.replace("⟦P1⟧", ""), revision + " 55.", revision + "\n## Extra",
                   revision.replace("⟦P1⟧", "⟦P2⟧"), revision + " *extra*"):
        with pytest.raises(ValueError):
            doc.reconstruct({block.id: broken})


def test_markdown_code_and_notes_stay_out_of_editable_blocks():
    text = (
        "---\ntitle: Protected\n---\n\n"
        "```markdown\nordinary seeming prose\n\nand more\n```\n\n"
        "<!-- Local metadata -->\n\nEditable text.\n\n"
        "## References\n\nAuthor. Reference.\n\n## Discussion\n\nAnother paragraph.\n"
    )
    doc = Document.prepare(text)
    assert [b.original for b in doc.blocks] == ["Editable text.", "Another paragraph."]


def test_reconstruction_prefix_dot_is_internal_but_sentence_period_is_not():
    doc = Document.prepare(r"The authors compare \*C.mə[r] with \*mən. They posit \*C. here.")
    [block] = doc.blocks
    assert list(block.spans.values()) == [r"\*C.mə[r]", r"\*mən", r"\*C."]
    assert doc.reconstruct({block.id: block.masked}) == doc.text
    with pytest.raises(ValueError, match="doubled punctuation"):
        doc.reconstruct({block.id: block.masked.replace("P2⟧.", "P2⟧..")})


def test_surface_mode_protects_forms_without_requiring_generated_placeholders(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text(BASELINE)
    backend = MockBackend()
    _, [result] = execute(
        path, {**config(), "surface_mode": True}, tmp_path / "runs", backend, ("A",), 1
    )
    assert result["released"] and result["changed"]
    assert "⟦" not in backend.calls[0]["paragraphs"]["p2"]
    [block] = Document.read(path, [r"^Beijing "]).blocks
    with pytest.raises(ValueError, match="protected text"):
        block.mask_candidate(block.original.replace(r"\*mə[r]", r"\*mə[n]"))


class MockBackend:
    identity = "synthetic-test"
    kind = "mock"

    def __init__(self, verdict="pass"):
        self.verdict = verdict
        self.calls = []

    def generate(self, model, settings, system, payload):
        data = json.loads(payload)
        self.calls.append(data)
        if "paragraphs" in data:
            answer = {
                key: value.replace("The comparison shows that ", "")
                for key, value in data["paragraphs"].items()
            }
        elif "candidate" in data:
            answer = {"verdict": self.verdict,
                      "issues": [] if self.verdict == "pass" else ["Lost qualification"]}
        else:
            answer = {"suggestion": "Keep evidential force"}
        return Reply(json.dumps(answer), model, {"total_tokens": 6})


def config():
    return {"version": 1, "model": "test", "settings": {"seed": 2}, "preferences": "concise",
            "lock_blocks": [r"^Beijing "]}


def test_checkpoint_reuses_exact_calls_and_does_not_publish_mock(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text(BASELINE)
    backend = MockBackend()
    out, results = execute(path, config(), tmp_path / "workspace", backend, ("A", "F"), 2)
    assert len(backend.calls) == 10
    assert all(r["changed"] and r["released"] and r["kind"] == "mock" for r in results)
    assert "diagnosis" in backend.calls[5]
    assert set(backend.calls[6]) == {"original", "candidate", "paragraph_order"}
    assert all("蚊，俗蟁。" not in json.dumps(call, ensure_ascii=False) for call in backend.calls)
    rerun, _ = execute(path, config(), tmp_path / "workspace", backend, ("A", "F"), 2)
    assert out == rerun
    assert len(backend.calls) == 10
    assert json.loads((out / "review/review-order.json").read_text()) == []
    assert (out / "private/F-02/generation.json").is_file()


def test_fidelity_rejection_rolls_back_but_keeps_proposed_diff(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text(BASELINE)
    out, [result] = execute(path, config(), tmp_path / "runs", MockBackend("fail"), ("A",), 1)
    assert result["verification"]["verdict"] == "fail"
    assert not result["released"]
    assert (out / "private/A-01/output.md").read_bytes() == path.read_bytes()
    assert (out / "private/A-01/changes.diff").read_text().startswith("--- input.md")


def test_feedback_links_to_blind_candidate_not_condition(tmp_path):
    review = tmp_path / "review"
    review.mkdir()
    (review / "candidate-fictitious.md").write_text("Candidate.")
    (review / "review-order.json").write_text('["candidate-fictitious"]')
    feedback = record_feedback(tmp_path, "candidate-fictitious", {"decision": "reject"})
    assert json.loads(feedback.read_text())["candidate"] == "candidate-fictitious"
    with pytest.raises(ValueError):
        record_feedback(tmp_path, "../private", {"decision": "accept"})


def test_strict_json_and_local_backend():
    with pytest.raises(ValueError, match="Duplicate"):
        parse_object('{"p1":"one","p1":"two"}')
    with pytest.raises(ValueError, match="loopback"):
        LocalChat("https://example.org/v1")
    assert Path(LocalChat("http://127.0.0.1:11434/v1").identity).name == "v1"


def test_review_diff_marks_missing_terminal_newline():
    assert diff("old", "new").endswith(
        "-old\n\\ No newline at end of file\n+new\n\\ No newline at end of file\n"
    )


def test_analysis_arm_uses_exactly_the_targeted_arm_examples(tmp_path, monkeypatch):
    path = tmp_path / "draft.md"
    path.write_text(BASELINE)
    backend = MockBackend()
    resources = {"general": [{"text": "Fixed example"}],
                 "targeted": [{"text": "Function-matched example"}],
                 "analysis": [{"v1": "Reasoning", "v2": "Grammar"}]}
    monkeypatch.setattr("src.rewriting.experiment.prepare_resources", lambda *args: resources)
    plan = {**config(), "examples": [{"work": "fictional"}]}
    execute(path, plan, tmp_path / "runs", backend, ("C", "D", "E"), 1)
    c, d, e = backend.calls[::2]
    assert c["examples"] != d["examples"] == e["examples"]
    assert "analysis" not in d and e["analysis"] == resources["analysis"]
    assert all("examples" not in check for check in backend.calls[1::2])


def test_resume_after_verifier_transport_failure(tmp_path):
    class Interrupted(MockBackend):
        def generate(self, model, settings, system, payload):
            if len(self.calls) == 1:
                raise OSError("local server disconnected")
            return super().generate(model, settings, system, payload)

    path = tmp_path / "draft.md"
    path.write_text(BASELINE)
    plan = (path, config(), tmp_path / "runs")
    interrupted = Interrupted()
    with pytest.raises(OSError, match="disconnected"):
        execute(*plan, interrupted, ("A",), 1)
    restored = MockBackend()
    _, [row] = execute(*plan, restored, ("A",), 1)
    assert row["released"]
    assert len(restored.calls) == 1 and "candidate" in restored.calls[0]


def test_output_limit_withholds_candidate_without_blocking_other_runs(tmp_path):
    class Truncating(MockBackend):
        def generate(self, model, settings, system, payload):
            reply = super().generate(model, settings, system, payload)
            if len(self.calls) == 1:
                reply.finish_reason = "length"
            return reply

    path = tmp_path / "draft.md"
    path.write_text(BASELINE)
    _, (first, second) = execute(path, config(), tmp_path / "runs", Truncating(), ("A",), 2)
    assert not first["released"] and first["verification"]["issues"] == [
        "Incomplete model output: length"
    ]
    assert second["released"]


def test_recovery_replays_the_same_generation_and_reviews_restored_paragraphs(tmp_path):
    class BadBlock(MockBackend):
        def generate(self, model, settings, system, payload):
            reply = super().generate(model, settings, system, payload)
            if "paragraphs" in json.loads(payload):
                values = json.loads(reply.text)
                values["p2"] += " ⟦P99⟧"
                reply.text = json.dumps(values)
            return reply

    path = tmp_path / "draft.md"
    text = BASELINE.replace("Beijing", "The comparison shows that evidence matters.\n\nBeijing")
    path.write_text(text)
    workspace = tmp_path / "runs"
    plan = config()
    backend = BadBlock()
    original, [strict] = execute(path, plan, workspace, backend, ("A",), 1)
    assert len(backend.calls) == 1 and not strict["released"]
    replay, [recovered] = execute(
        path, {**plan, "recover_blocks": True}, workspace, backend, ("A",), 1,
        recover_from=original,
    )
    assert replay != original and recovered["released"] and recovered["changed"]
    assert "p2" in recovered["recovered_blocks"]
    assert len(backend.calls) == 2 and "candidate" in backend.calls[-1]
    assert backend.calls[-1]["candidate"]["p2"] == backend.calls[-1]["original"]["p2"]

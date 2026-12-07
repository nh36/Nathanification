import json
import sqlite3
from pathlib import Path

import pytest

from src.rewriting.backend import Reply
from src.rewriting.document import Document
from src.rewriting.experiment import execute, inputs, load_config
from src.rewriting.openai_backend import OpenAIResponses
from src.rewriting.pipeline import json_text
from src.rewriting.prompt_plan import PromptPlan
from src.rewriting.prose import review
from src.rewriting.resources import sha

PLAN = Path("config/rewrite/mosquito-openai-v3.yaml")


def test_pandoc_edit_preserves_notation_note_and_locked_apparatus():
    original = (
        "# Evidence\n\nThe form \\emph{*hei}[^stem] corresponds to ⟨hei⟩ and /hej/ "
        "in Section 2.\n\n[^stem]: Evidence stays fixed.\n"
    )
    doc = Document.prepare(original, flexible=True, pandoc=True)
    [block] = doc.blocks
    assert doc.reconstruct({block.id: block.masked}) == original
    assert doc.local_context([block.id], 0) == original
    valid = block.original.replace("corresponds to", "is compatible with")
    rendered = doc.render({block.id: block.normalize_revision(valid, masked=False)})
    assert rendered == original.replace("corresponds to", "is compatible with")
    for wrong in (valid.replace("⟨hei⟩", "⟨heg⟩"),
                  valid.replace(r"\emph", r"\textsuperscript"),
                  valid.replace(r"\emph{*hei}[^stem]", r"\emph{*hei}") + "[^stem]"):
        with pytest.raises(ValueError):
            block.normalize_revision(wrong, masked=False)


def test_opt_in_literal_abstract_edit_does_not_touch_other_metadata():
    source = "---\ntitle: Example\nabstract: |\n  We read the\n  evidence.\n---\n\nBody.\n"
    doc = Document.prepare(source, flexible=True, pandoc=True, abstract=True)
    abstract, _ = doc.blocks
    assert abstract.id == "abstract"
    assert doc.reconstruct({b.id: b.masked for b in doc.blocks}) == source
    draft = abstract.normalize_revision("We examine the evidence.", masked=False)
    assert doc.render({"abstract": draft}) == source.replace(
        "We read the\n  evidence.", "We examine the evidence.",
    )
    assert doc.local_context(["abstract"], 0).endswith("---\n\n")


def test_pandoc_caption_cannot_become_ordinary_prose():
    source = "| A |\n|---|\n| B |\n\n: The evidence.\n"
    doc = Document.prepare(source, flexible=True, pandoc=True)
    [caption] = doc.blocks
    with pytest.raises(ValueError, match="table caption"):
        caption.normalize_revision("The evidence.", masked=False)
    assert caption.normalize_revision(caption.original, masked=False) == caption.original


@pytest.mark.parametrize("ids", [("C1",), ("C1", "C1"), ("C1", "unknown"), ("C2", "C1")])
def test_identified_review_requires_exact_coverage(ids):
    result = review(json_text({
        "verdict": "pass", "issues": [],
        "commitments": [{"id": key, "label": "Witness", "original": "attested",
                         "revised": "attests", "status": "preserved"} for key in ids],
    }), "It is attested.", "The witness attests it.", assess=True, expected_ids={"C1", "C2"})
    assert result["verdict"] == ("pass" if ids == ("C2", "C1") else "uncertain")


def official_client(handler):
    openai = pytest.importorskip("openai")
    httpx = pytest.importorskip("httpx")
    return openai.OpenAI(
        api_key="test-not-a-real-secret", max_retries=0,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )


def test_responses_sdk_request_stateless_and_metered(tmp_path):
    httpx = pytest.importorskip("httpx")

    def handler(request):
        assert request.url.path == "/v1/responses"
        body = json.loads(request.content)
        assert body == {
            "model": "gpt-6.2-astra", "input": "Synthetic input.",
            "instructions": "Edit.", "store": False, "max_output_tokens": 200,
            "reasoning": {"effort": "medium"},
        }
        return httpx.Response(200, headers={"x-request-id": "req_test"}, json={
            "id": "resp_test", "model": "gpt-6.2-astra-snapshot", "status": "completed",
            "output": [{"type": "message", "id": "msg_test", "role": "assistant",
                        "status": "completed", "content": [
                            {"type": "output_text", "text": "Synthetic revision.",
                             "annotations": []},
                        ]}],
            "usage": {"input_tokens": 200, "input_tokens_details": {
                          "cached_tokens": 100, "cache_write_tokens": 50,
                          "cache_write_tokens_details": {
                              "ttl_30m_tokens": 40, "ttl_12h_tokens": 10,
                          },
                      },
                      "output_tokens": 50, "output_tokens_details": {"reasoning_tokens": 10},
                      "total_tokens": 250},
        })

    client = official_client(handler)
    path = tmp_path / "ledger.sqlite3"
    backend = OpenAIResponses(load_config(PLAN)["openai"], path, client=client)
    reply = backend.generate("gpt-6.2-astra", {
        "max_output_tokens": 200, "reasoning": {"effort": "medium"},
    }, "Edit.", "Synthetic input.")
    assert (reply.text, reply.response_id, reply.request_id) == (
        "Synthetic revision.", "resp_test", "req_test",
    )
    assert reply.model == "gpt-6.2-astra-snapshot" and reply.cost == pytest.approx(0.00304)
    assert reply.usage["input_tokens_details"]["cached_tokens"] == 100
    assert b"test-not-a-real-secret" not in path.read_bytes()
    with pytest.raises(ValueError, match="stateful"):
        backend.generate("gpt-6.2-astra", {"store": True}, "Edit.", "Text.")


def test_retry_reserves_budget_and_redacts_provider_errors(tmp_path, monkeypatch):
    httpx = pytest.importorskip("httpx")

    attempts = []

    def handler(request):
        attempts.append(request.url.path)
        return httpx.Response(503, json={"error": {"message": "DO NOT LOG THIS SERVER BODY"}})

    monkeypatch.setattr("src.rewriting.openai_backend.time.sleep", lambda _: None)
    plan = load_config(PLAN)["openai"]
    ledger = tmp_path / "ledger.sqlite3"
    backend = OpenAIResponses({**plan, "max_usd": 0.035}, ledger,
                              client=official_client(handler))
    with pytest.raises(OSError, match="spending limit"):
        backend.generate("gpt-6.2-astra", {"max_output_tokens": 100}, "Edit.", "Synthetic data.")
    assert len(attempts) == 1
    with sqlite3.connect(ledger) as db:
        state, detail = db.execute("SELECT status,detail FROM api_attempts").fetchone()
    assert state == "api_error" and json.loads(detail)["status"] == 503
    assert "DO NOT LOG" not in detail
    resumed = OpenAIResponses({**plan, "max_usd": 0.035}, ledger,
                              client=official_client(handler))
    with pytest.raises(OSError, match="spending limit"):
        resumed.generate("gpt-6.2-astra", {"max_output_tokens": 100}, "Edit.", "Synthetic data.")
    assert len(attempts) == 1


def test_prompt_components_versioning_controls_and_native_review_schema():
    cfg = load_config(PLAN)
    base = dict(task="task", examples=["authentic"], analysis=["analysis"], protected={},
                read_only_context="read only", conventions="", output="Prose", target="edit me")
    c = PromptPlan(cfg, "C")
    d = PromptPlan(cfg, "D")
    assert c.build("rewrite", base)[0] == d.build("rewrite", base)[0]
    assert [section for section in d.build("rewrite", base)[1].split("\n\n")
            if not section.startswith("## Analysis")] == c.build("rewrite", base)[1].split("\n\n")
    assert c.build("rewrite", base)[1].endswith("edit me")
    assert "authentic" not in PromptPlan(cfg, "A").build("rewrite", base)[1]
    model, settings, *_ = c.request("grammar", "default", {}, dict(
        read_only_context="", target_id="p1", neighbors={}, original="old", revised="new",
    ))
    assert model == "default"
    assert settings["text"]["format"]["strict"] is True
    assert "text" not in c.request("rewrite", "default", {}, base)[1]
    cfg["operations"]["rewrite"]["templates"] = ["../../private"]
    with pytest.raises(ValueError, match="Invalid versioned prompt"):
        PromptPlan(cfg).hashes()


class Stub:
    identity = "synthetic-sdk-test"
    provider = "openai"
    sdk_version = "mock"
    kind = "mock"

    def __init__(self):
        self.calls = []

    def generate(self, model, settings, system, payload):
        self.calls.append((model, settings, system, payload))
        if "independently of style" in system:
            return Reply(json_text({"verdict": "pass", "issues": [], "commitments": [{
                "label": "Attestation", "original": "attested in the tablets",
                "revised": "tablets attest", "status": "preserved",
            }]}), model, {}, response_id="mock")
        if "grammar, syntax" in system:
            return Reply('{"verdict":"pass","issues":[]}', model, {}, response_id="mock")
        if system.startswith("Identify the claims"):
            return Reply("Synthetic comprehension.", model, {})
        if system.startswith("Identify the smallest"):
            return Reply("Synthetic diagnosis.", model, {})
        if system.startswith("Choose the supplied function tags"):
            return Reply('{"functions":["audit-evidence-provenance"]}', model, {})
        return Reply("The tablets attest the reading.", model, {}, response_id="mock")


def test_api_dispatch_gate_and_fresh_review(tmp_path):
    source = tmp_path / "test.md"
    source.write_text("# Heading\n\nThe reading is attested in the tablets.\n", encoding="utf-8")
    cfg = load_config(PLAN)
    del cfg["input_sha256"]
    cfg["targets"] = ["p2"]
    cfg["operations"]["grammar"]["model"] = "synthetic-review-model"
    stub = Stub()
    args = (source, cfg, tmp_path / "runs", stub, ("B",), 1)
    with pytest.raises(ValueError, match="transmission approval"):
        execute(*args)
    _, _, scope = inputs(source, cfg, ("B",), 1, Path("."))
    approval = {"provider": "openai", "permission_to_transmit": True,
                "scope_sha256": sha(json_text(scope))}
    with pytest.raises(ValueError, match="transmission approval"):
        execute(*args[:-1], 2, authorization=approval)
    assert not stub.calls
    folder, [result] = execute(*args, authorization=approval)
    assert result["changed"] and result["author_decision"] == "pending"
    assert result["api_totals"]["completed_responses"] == 3
    assert stub.calls[2][0] == "synthetic-review-model"
    assert "Preferences" in stub.calls[0][3] and "Preferences" not in stub.calls[1][3]
    assert "# Heading" in stub.calls[1][3]
    recorded = json.loads((folder / "private/B-01/p2-generation.json").read_text())
    assert "v1/rewrite" in recorded["request"]["templates"]
    assert recorded["output_sha256"] == sha("The tablets attest the reading.")
    assert not (folder / "private/B-01/p2-generation-pending.json").exists()


def test_comparison_and_dynamic_retrieval_share_only_intended_material(tmp_path, monkeypatch):
    source = tmp_path / "test.md"
    source.write_text("The reading is attested in the tablets.\n", encoding="utf-8")
    cfg = load_config(PLAN)
    del cfg["input_sha256"]
    cfg["targets"] = ["p1"]
    resources = {
        "general": [], "targeted": [{"text": "fixed authentic excerpt"}],
        "analysis": [{"v2": "fixed analysis"}],
        "pool": [
            {"functions": ["test-evidential-sufficiency"], "example": {"text": "not selected"},
             "analysis": {"v2": "not selected"}},
            {"functions": ["audit-evidence-provenance"],
             "example": {"text": "selected excerpt"}, "analysis": {"v2": "selected analysis"}},
        ],
    }
    monkeypatch.setattr("src.rewriting.experiment.prepare_resources", lambda *a, **k: resources)
    conditions = tuple("ABCDE")
    stub = Stub()
    stub.kind = "model"
    _, _, scope = inputs(source, cfg, conditions, 1, Path("."))
    folder, results = execute(source, cfg, tmp_path / "runs", stub, conditions, 1, authorization={
        "provider": "openai", "permission_to_transmit": True, "scope_sha256": sha(json_text(scope)),
    })
    assert all(row["changed"] for row in results)
    requests = {
        condition: json.loads(
            (folder / f"private/{condition}-01/p1-generation.json").read_text()
        )["request"]
        for condition in conditions
    }
    assert "Preferences" not in requests["A"]["payload"]
    assert "Examples" not in requests["A"]["payload"]
    assert "Preferences" in requests["B"]["payload"]
    assert "fixed authentic excerpt" in requests["C"]["payload"]
    assert requests["C"]["payload"] == requests["D"]["payload"].replace(
        '\n\n## Analysis\n[{"v2": "fixed analysis"}]', ""
    )
    assert "selected excerpt" in requests["E"]["payload"]
    assert "not selected" not in requests["E"]["payload"]
    assert "Synthetic diagnosis." in requests["E"]["payload"]
    assert "Preferences" in requests["E"]["payload"]
    [label] = json.loads((folder / "review/review-order.json").read_text())
    checks = json.loads((folder / f"review/verification/{label}.json").read_text())
    assert checks["changed_paragraph_checks"] == {"p1": {"grammar": "pass", "scholarship": "pass"}}
    reading_copy = (folder / "review/reading-copy.md").read_text()
    assert label in reading_copy and "The reading is attested in the tablets." in reading_copy
    assert reading_copy.count("The tablets attest the reading.") == 1


def test_protection_repair_is_independently_verified(tmp_path):
    source = tmp_path / "draft.md"
    source.write_text("This reading is attested in the tablets at *hei*.\n")
    cfg = load_config(PLAN)
    del cfg["input_sha256"]
    cfg["targets"] = ["p1"]
    cfg["repair_protection"] = True

    class BrokenForm(Stub):
        def generate(self, model, settings, system, payload):
            reply = super().generate(model, settings, system, payload)
            if reply.text == "The tablets attest the reading.":
                form = "hei" if "## Issues" in payload else "heg"
                return Reply(f"The tablets attest the reading at *{form}*.", model, {})
            return reply

    _, _, scope = inputs(source, cfg, ("A",), 1, Path("."))
    _, [result] = execute(source, cfg, tmp_path / "runs", BrokenForm(), ("A",), 1,
                          authorization={"provider": "openai", "permission_to_transmit": True,
                                         "scope_sha256": sha(json_text(scope))})
    row = result["targets"]["p1"]
    assert row["protection_repaired"] and row["outcome"] == "accepted"
    assert set(row["initial_review"]) == {"scholarship", "grammar"}


def test_failed_assembled_group_does_not_restore_unrelated_edit(tmp_path):
    source = tmp_path / "draft.md"
    original = "The reading is attested in the tablets."
    source.write_text("\n\n".join([original] * 3) + "\n")
    cfg = load_config(PLAN)
    del cfg["input_sha256"]
    cfg.update(targets=["p1", "p2", "p3"], target_groups=[["p1", "p2"], ["p3"]],
               verify_within_groups=True, repair=False)

    class Partial(Stub):
        def generate(self, model, settings, system, payload):
            reply = super().generate(model, settings, system, payload)
            if "grammar, syntax" in system:
                if "## Target id\np2\n" in payload or (
                    "## Target id\np1\n" in payload and "## Neighbors" not in payload
                ):
                    return Reply("not valid JSON", model, {})
            if "Return exactly 2 target" in payload:
                return Reply(f"{reply.text}\n\n{reply.text}", model, {})
            return reply

    _, _, scope = inputs(source, cfg, ("A",), 1, Path("."))
    folder, [result] = execute(source, cfg, tmp_path / "runs", Partial(), ("A",), 1,
                               authorization={"provider": "openai", "permission_to_transmit": True,
                                              "scope_sha256": sha(json_text(scope))})
    assert result["targets"]["p1"]["assembled_review"]["grammar"]["verdict"] == "uncertain"
    assert (folder / "private/A-01/output.md").read_text().splitlines()[::2] == [
        original, original, "The tablets attest the reading.",
    ]

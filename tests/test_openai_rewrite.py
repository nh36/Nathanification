import json
import sqlite3
from decimal import Decimal
from functools import partial
from pathlib import Path
from zipfile import ZipFile

import pytest
from click.testing import CliRunner

from src.cli import main
from src.rewriting import prepared as prepared_runner
from src.rewriting.backend import Reply
from src.rewriting.document import Document
from src.rewriting.experiment import execute, inputs, load_config
from src.rewriting.openai_backend import Budget, OpenAIResponses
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


@pytest.fixture
def prepared_trial(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_LOG", raising=False)
    original = "The synthetic original."
    rejected = "The synthetic rejected revision."
    requests = {
        arm: {
            "instructions": f"Synthetic {arm} prompt.",
            "input": f"<target>\n{original}\n</target>",
            "model": "gpt-6.2-astra", "max_output_tokens": 500, "store": False,
            "reasoning": {"effort": "low"},
        }
        for arm in prepared_runner.ARMS
    }
    request_file = tmp_path / "proposed-requests.json"
    request_file.write_text(json_text(requests), encoding="utf-8")
    (tmp_path / "reference-and-preflight.json").write_text(json_text({
        "target": {"sha256": sha(original)},
        "requests": {arm: {"body_sha256": sha(json_text(body))} for arm, body in requests.items()},
    }), encoding="utf-8")
    (tmp_path / "reading-copy-preflight.md").write_text(
        f"# Preflight\n\n## Frozen original\n\n{original}\n\n"
        f"## Previously rejected revision\n\n{rejected}\n", encoding="utf-8",
    )
    ledger = tmp_path / "existing.sqlite3"
    budget = Budget(ledger, 3)
    args = ["rewrite-prepared", "--workspace", str(tmp_path), "--ledger", str(ledger)]
    approve = ["--approve", sha(request_file.read_bytes())]
    return requests, budget, tmp_path / "run", args, approve


def test_prepared_preview_and_approval_guards(prepared_trial):
    _, budget, run, args, approve = prepared_trial
    runner = CliRunner()
    preview = runner.invoke(main, args)
    assert preview.exit_code == 0 and approve[1] in preview.output
    assert "Offline preview" in preview.output and not run.exists()
    wrong = runner.invoke(main, args + ["--approve", "wrong"])
    assert wrong.exit_code != 0 and "Approval must match" in wrong.output
    low = runner.invoke(main, args + approve + ["--max-usd", "0.01"])
    assert low.exit_code != 0 and "exceeds approved limit" in low.output
    budget.reserve("prior", "gpt-6.2-astra", Decimal("2.99"))
    blocked = runner.invoke(main, args + approve)
    assert blocked.exit_code != 0 and "existing USD 3 spending ledger" in blocked.output
    assert not run.exists()


@pytest.mark.parametrize("outcome", ["completed", "api_error", "incomplete"])
def test_prepared_dispatch_and_packet(prepared_trial, monkeypatch, outcome):
    httpx = pytest.importorskip("httpx")
    requests, budget, run, args, approve = prepared_trial
    sent = []

    def handler(request):
        arm = prepared_runner.ARMS[len(sent)]
        body = json.loads(request.content)
        sent.append(body)
        assert request.url.path == "/v1/responses" and body == requests[arm]
        if outcome == "api_error" and len(sent) == 2:
            return httpx.Response(503, json={"error": {"message": "Private error detail"}})
        status = outcome if len(sent) == 2 else "completed"
        return httpx.Response(200, headers={"x-request-id": f"req_{arm}"}, json={
            "id": f"resp_{arm}", "model": "gpt-6.2-astra", "status": status,
            "output": [{"type": "message", "id": f"msg_{arm}", "role": "assistant",
                        "status": "completed", "content": [
                            {"type": "output_text", "text": f"Synthetic output {len(sent)}.",
                             "annotations": []},
                        ]}],
            "usage": {"input_tokens": 100, "input_tokens_details": {"cached_tokens": 0},
                      "output_tokens": 50, "output_tokens_details": {"reasoning_tokens": 0},
                      "total_tokens": 150},
            "extra_response_field": "kept in the complete response",
        })

    backend = partial(OpenAIResponses, client=official_client(handler))
    monkeypatch.setattr(prepared_runner, "OpenAIResponses", backend)
    monkeypatch.setenv("OPENAI_API_KEY", "mock-only")
    runner = CliRunner()
    result = runner.invoke(main, args + approve)
    assert sent == list(requests.values())
    private = run / "private"
    arm = private / "direct-imitation"
    raw = json.loads((arm / "response.json").read_text())
    reply = json.loads((arm / "reply.json").read_text())
    assert raw["extra_response_field"] == "kept in the complete response"
    assert reply["usage"]["total_tokens"] == raw["usage"]["total_tokens"] == 150
    assert reply["request_id"] == "req_direct-imitation"
    assert json.loads((arm / "request.json").read_text()) == requests["direct-imitation"]
    with sqlite3.connect(budget.path) as db:
        statuses = db.execute("SELECT status FROM api_attempts ORDER BY id").fetchall()
    archive = run / "author-review.zip"
    if outcome == "api_error":
        assert result.exit_code != 0 and "Private error detail" not in result.output
        assert statuses == [("completed",), ("api_error",)] and not archive.exists()
    elif outcome == "incomplete":
        assert result.exit_code != 0 and "incomplete or empty" in result.output
        assert statuses == [("completed",), ("incomplete",)] and not archive.exists()
        assert (private / "ordinary-edit" / "response.json").exists()
    else:
        assert result.exit_code == 0, result.output
        assert statuses == [("completed",), ("completed",)]
        key = json.loads((private / "blind-key.json").read_text())
        assert set(key.values()) == {"original", "previously-rejected", *requests}
        with ZipFile(archive) as packet:
            assert packet.namelist() == ["reading-copy.md"]
            reading = packet.read("reading-copy.md").decode()
        for text in ("The synthetic original.", "The synthetic rejected revision.",
                     "Synthetic output 1.", "Synthetic output 2."):
            assert text in reading
        assert all(f"## Candidate {label}" in reading for label in key)
        assert all(arm not in reading for arm in requests)
    replay = runner.invoke(main, args + approve)
    assert replay.exit_code != 0 and "no replay" in replay.output and len(sent) == 2


def test_prepared_replication_uses_dedicated_ledger_and_blinds_each_pair(
    prepared_trial, monkeypatch
):
    httpx = pytest.importorskip("httpx")
    requests, initial_budget, run, args, _ = prepared_trial
    workspace = run.parent
    pairs, targets = {}, {}
    for number in range(1, 5):
        target = f"P{number}"
        original = f"Original {number}."
        pairs[target] = {
            arm: {**body, "input": prepared_runner.target_input(original)}
            for arm, body in requests.items()
        }
        targets[target] = {"original_sha256": sha(original), "requests": {
            arm: {"body_sha256": sha(json_text(body))} for arm, body in pairs[target].items()
        }}
    encoded = json_text(pairs)
    (workspace / "proposed-requests.json").write_text(encoded, encoding="utf-8")
    (workspace / "reference-and-preflight.json").write_text(json_text({
        "protocol": "hay-direct-imitation-replication-v1", "targets": targets,
    }), encoding="utf-8")
    args = args[:-2] + ["--replication"]
    sent = []

    def handler(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={
            "id": f"resp_{len(sent)}", "model": "gpt-6.2-astra", "status": "completed",
            "output": [{"type": "message", "content": [
                {"type": "output_text", "text": f"Revision {len(sent)}."},
            ]}],
        })

    monkeypatch.setattr(prepared_runner, "OpenAIResponses",
                        partial(OpenAIResponses, client=official_client(handler)))
    runner = CliRunner()
    preview = runner.invoke(main, args)
    assert preview.exit_code == 0 and "8 requests" in preview.output and not run.exists()
    args += ["--approve", sha(encoded)]
    no_limit = runner.invoke(main, args)
    assert no_limit.exit_code != 0 and "spending ceiling" in no_limit.output and not sent
    monkeypatch.setenv("OPENAI_API_KEY", "mock-only")
    result = runner.invoke(main, args + ["--max-usd", "1"])
    assert result.exit_code == 0, result.output
    assert sent == [body for pair in pairs.values() for body in pair.values()]
    with sqlite3.connect(initial_budget.path) as db:
        assert db.execute("SELECT count(*) FROM api_attempts").fetchone() == (0,)
    private = run / "private"
    with sqlite3.connect(private / "spend.sqlite3") as db:
        assert db.execute("SELECT count(*) FROM api_attempts").fetchone() == (8,)
    key = json.loads((private / "blind-key.json").read_text())
    assert len(key) == 12
    for target in pairs:
        assert {entry["source"] for entry in key.values() if entry["target"] == target} == {
            "original", *requests,
        }
    with ZipFile(run / "author-review.zip") as packet:
        reading = packet.read("reading-copy.md").decode()
    assert all(f"## Passage {target}" in reading for target in pairs)
    assert all(f"### Candidate {label}" in reading for label in key)
    assert all(arm not in reading for arm in requests)


def test_prepared_reference_selection_keeps_controls_and_blinds_each_set(
    prepared_trial, monkeypatch
):
    httpx = pytest.importorskip("httpx")
    requests, prior_budget, run, args, _ = prepared_trial
    workspace = run.parent
    args = args[:-2] + ["--reference-selection"]
    arms = prepared_runner.REFERENCE_ARMS
    start, end = prepared_runner.REFERENCE_START, prepared_runner.REFERENCE_END
    target_input = prepared_runner.target_input
    frozen = {**requests["direct-imitation"],
              "input": f"{start}Fixed prose.{end}{target_input('Earlier passage.')}"}
    baseline = workspace / "baseline"
    baseline.mkdir()
    baseline_text = json_text({"direct-imitation": frozen})
    (baseline / "proposed-requests.json").write_text(baseline_text, encoding="utf-8")
    monkeypatch.setattr(prepared_runner, "BASELINE", baseline)
    monkeypatch.setattr(prepared_runner, "BASELINE_REQUEST_SHA", sha(baseline_text))
    bundles, targets, originals = {}, {}, {}
    for number in range(1, 4):
        target = f"T{number}"
        originals[target] = original = f"Synthetic original {number}."
        targets[target] = {"original_sha256": sha(original), "requests": {}}
        bundles[target] = {}
        for arm in arms:
            ref = "Fixed prose." if arm == "A" else f"Synthetic reference {arm}{number}."
            body = {**frozen, "input": f"{start}{ref}{end}{target_input(original)}"}
            bundles[target][arm] = body
            targets[target]["requests"][arm] = {
                "body_sha256": sha(json_text(body)), "reference_sha256": sha(ref),
            }
    request_file = workspace / "proposed-requests.json"
    preflight = json_text({
        "protocol": "reference-selection-v1", "targets": targets,
        "baseline_requests_sha256": sha(baseline_text),
    })
    (workspace / "reference-and-preflight.json").write_text(preflight, encoding="utf-8")
    sent = []

    def handler(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={
            "id": f"resp_{len(sent)}", "model": "gpt-6.2-astra", "status": "completed",
            "output": [{"type": "message", "content": [
                {"type": "output_text", "text": f"Synthetic revision {len(sent)}."},
            ]}],
            "usage": {"input_tokens": 100, "output_tokens": 40, "total_tokens": 140},
        })

    monkeypatch.setattr(prepared_runner, "OpenAIResponses",
                        partial(OpenAIResponses, client=official_client(handler)))
    runner = CliRunner()
    body = bundles["T1"]["B"]
    for key, value in (
        ("instructions", "Changed instructions."),
        ("input", f"{start}Synthetic reference B1.{end}{target_input('Wrong original.')}"),
    ):
        request_file.write_text(json_text({
            **bundles, "T1": {**bundles["T1"], "B": {**body, key: value}},
        }), encoding="utf-8")
        result = runner.invoke(main, args)
        assert result.exit_code != 0 and "frozen settings differ" in result.output

    encoded = json_text(bundles)
    request_file.write_text(encoded, encoding="utf-8")
    preview = runner.invoke(main, args)
    assert preview.exit_code == 0 and "12 requests" in preview.output
    approve = ["--approve", sha(encoded)]
    assert approve[1] in preview.output
    for flags, error in (([], "spending ceiling"),
                         (["--max-usd", "0.01"], "exceeds approved limit")):
        blocked = runner.invoke(main, args + approve + flags)
        assert blocked.exit_code != 0 and error in blocked.output
    assert not sent and not run.exists()
    monkeypatch.setenv("OPENAI_API_KEY", "mock-only")
    dispatch = args + approve + ["--max-usd", "1"]
    result = runner.invoke(main, dispatch)
    assert result.exit_code == 0, result.output
    assert sent == [body for group in bundles.values() for body in group.values()]
    private = run / "private"
    assert (private / "reference-and-preflight.json").read_text() == preflight
    assert len(list(private.glob("T*/*/response.json"))) == 12
    assert all(json.loads(p.read_text())["usage"]["total_tokens"] == 140
               for p in private.glob("T*/*/reply.json"))
    with sqlite3.connect(private / "spend.sqlite3") as db:
        assert db.execute("SELECT count(*) FROM api_attempts").fetchone() == (12,)
    with sqlite3.connect(prior_budget.path) as db:
        assert db.execute("SELECT count(*) FROM api_attempts").fetchone() == (0,)
    key = json.loads((private / "blind-key.json").read_text())
    assert len(key) == 15
    with ZipFile(run / "author-review.zip") as packet:
        assert packet.namelist() == ["reading-copy.md"]
        reading = packet.read("reading-copy.md").decode()
    assert "Synthetic reference" not in reading and "Fixed prose." not in reading
    for target, original in originals.items():
        assert f"## Passage {target}" in reading and original in reading
        by_target = {label: row["source"] for label, row in key.items()
                     if row["target"] == target}
        assert set(by_target.values()) == {"original", *arms}
        assert all(f"### Candidate {label}" in reading for label in by_target)
    replay = runner.invoke(main, dispatch)
    assert replay.exit_code != 0 and "no replay" in replay.output and len(sent) == 12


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

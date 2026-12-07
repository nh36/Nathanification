import json

import pytest

from scripts.run_style_trial import generation_prompt, main
from src.rewriting.prompt_plan import PromptPlan
from src.rewriting.resources import sha
from src.rewriting.style import section_protection, style_diagnostics


def test_diagnostics_surface_contrast_without_rewriting_the_source():
    samples = [
        ("The question is not whether the form survives, but whether it is inherited.",
         "not_X_but_Y"),
        ("The gloss establishes case, not the history of the stem.", "X_not_Y"),
        ("The distribution suggests analogy rather than regular change.", "X_rather_than_Y"),
    ]
    for text, expected in samples:
        result = style_diagnostics(text)
        assert expected in {row["pattern_name"] for row in result["rhetorical_negation"]}
        assert "verdict" not in result


def test_density_signals_do_not_count_citation_punctuation_or_display_rows():
    result = style_diagnostics(
        "This history has three steps: the form is retained; it contracts; it gains a glide "
        "[see Smith 2020: 12; Jones 1990: 4].\n| X: foo; bar |\n"
    )
    assert result["colon_count"] == 1
    assert result["semicolon_count"] == 2
    assert len(result["possible_density"]) == 1


def test_trial_adds_guidance_without_changing_task_or_leaking_heldout():
    scope = {"targets": {"sample": "The two nouns occur together."},
             "witness": {"text": "Reference material only."},
             "negative_examples": ["Synthetic rejected wording"],
             "guidance": {"sample": "Test scope."}, "heldout": {"hidden": "Hold out this prose."}}
    a, b, c, d = [generation_prompt(scope, "sample", arm) for arm in "ABCD"]
    assert a[0] == b[0]
    assert c[0] == d[0]
    assert {**a[1], "authentic_reference": scope["witness"]["text"]} == b[1]
    assert {**b[1], "negative_examples": scope["negative_examples"]} == c[1]
    assert {**c[1], "analytical_guidance": scope["guidance"]["sample"]} == d[1]


def test_section_protection_allows_breaks_but_rejects_changed_forms():
    source = "The witness has ⟨heg⟩[^stem]. The age is doubtful."
    divided = "The witness has ⟨heg⟩[^stem].\n\nThe age is doubtful."
    assert not section_protection(source, divided)
    assert section_protection(source, divided.replace("⟨heg⟩", "⟨heig⟩"))


def test_trial_rejects_existing_output_before_opening_a_ledger(tmp_path, monkeypatch, capsys):
    plan = PromptPlan({})
    templates = {f"v2/{name}": sha(plan.template(f"v2/{name}")) for name in (
        "readable-rewrite", "authorial-style", "style-review", "style-fidelity",
    )}
    raw = json.dumps({"max_usd": 3, "templates": templates}).encode()
    scope = tmp_path / "scope.json"
    scope.write_bytes(raw)
    output = tmp_path / "trial"
    output.mkdir()
    monkeypatch.setattr("sys.argv", [
        "run_style_trial", str(scope), "--approve", sha(raw), "--output", str(output),
    ])
    with pytest.raises(SystemExit, match="2"):
        main()
    assert "existing trial will not be replayed" in capsys.readouterr().err
    assert not list(output.iterdir())

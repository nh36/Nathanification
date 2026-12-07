# Nathanification repository instructions

## Build, test, and lint

Run commands from the repository root: the CLI defaults to `config/` relative to the working directory, and corpus commands use checkout-relative paths. Use Python 3.10 or newer.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pip wheel --no-deps --wheel-dir outputs/wheels .
python -m pytest
python -m pytest tests/test_editorial.py::test_map_rejects_duplicate_yaml_keys
ruff check src tests scripts
```

The wheel uses Hatchling. Ruff is configured in `pyproject.toml`; the checkout has existing lint findings, so distinguish them from regressions in changed files. See [QUICKSTART.md](../QUICKSTART.md) for CLI examples.

## Architecture

- The Click entry point is `nathanify` (`python -m src.cli`). `analyze` extracts document text via `src/ingest/`, then runs `RuleEngine`; `quick` runs the same engine on snippets or files. Detectors feed a shared `AnalysisResult` with position-sorted `RuleFlag`s, which the CLI and `src/reports/` render as diagnostic output. Flags retain offsets into the analyzed text and carry severity, explanation, and a suggestion rather than rewriting the source.
- `config/` holds policy and phrase data. Follow the consuming code when changing policy: the engine loads `dispreferred.yaml` and `preferences.yaml`, but configuration entries are not automatically active checks. Script detection is part of the engine; transliteration checking and Tibetan Wylie/phonemic conversion are separate. Consult [transliteration conventions](../config/transliteration_conventions.md) and `config/script_policies.yaml`: preserve original scripts and diacritics, use UTF-8/NFC, and distinguish venue- or audience-specific notation from global preferences.
- The editorial workflow is independent of the style scores. `architecture` inventories Pandoc Markdown structure; `map-check` validates edition-bound YAML in `editorial/maps/`; `python -m src.editorial.precedents relative-chronology` retrieves mapped passages by argumentative function, not a relevance score. Close reading and proposed revisions are reviewed separately from these local, deterministic commands. The [original brief](../README_nathanification_machine.md) describes the intended model-assisted layer; the [editorial workflow](../editorial/WORKFLOW.md) describes how it is used today.
- `src/scoring/` computes corpus-level profiles, not the draft diagnostics. Treat saved `style_profile/` results as snapshot-dependent evidence, not enforced rules. See [editorial/AUDIT.md](../editorial/AUDIT.md) for provenance and `python -m src.cli corpus-audit` for a read-only inventory (`--replay` reruns two curated analyzers in memory). Use a fresh `ingest --output` directory: its `id`-based `documents.jsonl` and `texts.jsonl` can overwrite the legacy `doc_id`-based inputs in `data/processed/`.

## Editorial conventions

- Start with the [publication register](../editorial/catalog/README.md) and local holdings before looking online. Add edition witnesses to the existing work where possible, and bind each map to the exact witness read. Keep raw publications, extracted text, and working outputs in ignored storage (`corpus/`, `data/`, `outputs/`).
- Follow the [argument-map format](../editorial/README.md#record-format): pin the edition by SHA-256, use inclusive printed-page or Markdown line ranges with a short locating cue, and keep reasoning links separate from presentation order. Keep attestations, philological readings, and historical inferences distinct; attribute each claim and mark links as explicit or inferred. Keep IDs stable across revisions when their roles stay the same. Run `python -m src.cli map-check editorial/maps/hay-canterbury.yaml` to check a tracked example; pass `--source path/to/pinned.md` to also check edition bytes and Markdown cues. Verify PDF anchors and scholarly interpretations against the source.
- Map the argument before proposing revisions. Retrieve precedents by function and read their surrounding evidence; distinguish declared preferences from corpus observations and disciplinary conventions. Current preferences favor substantive parent sections, sparing subdivision, and transitions that carry the argument through continuous prose. Record decisions on the reading and the proposed edit separately; apply only authorized edits, then re-pin and compare the affected map entries to check that evidence, attribution, and scope survived.

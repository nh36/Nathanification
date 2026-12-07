# Local scholarly rewriting

The Python CLI prepares a section of Markdown or plain text, masks sensitive
spans, and asks a local chat model for an ID-to-paragraph revision. It restores
exact protected material and independently checks fidelity in a new conversation
before releasing a candidate. The review call sees original and rewritten
English, not the generation prompt, analysis, examples, or condition. Use
`verify_model` in the YAML to choose a different local reviewer if desired. Even
a different model is not an independent human scholarly assessment.

Install from the repository root in Python 3.10+ with `pip install -e ".[dev]"`.
Set up a local implementation of `/v1/chat/completions`; this transport forbids
remote endpoints, proxies, and redirects. The Python `Backend` protocol allows
other transports without coupling the editor to a provider SDK. For the first
experiment, on Apple Silicon, `pip install mlx-lm` in a **separate** environment
and run `mlx_lm.server --model mlx-community/Qwen3-4B-Instruct-2507-4bit
--host 127.0.0.1 --port 18088`. The model download is separate from inference;
do not use a local proxy that forwards manuscript content to a hosted model.

```sh
nathanify rewrite draft.md --output outputs/revised.md \
  --config config/rewrite/local-v1.yaml --endpoint http://127.0.0.1:18088/v1
```

This general example uses a compact preferences statement when no examples are
configured. For retrieval use a configuration with local edition-pinned PDF
paths, printed locators, short unique excerpt cues, function tags, and aligned
analytical references. The ranker matches configured editorial function tags
against a curated local pool; it is not a semantic search over all dossiers.
`exclude` accepts work IDs and declared family IDs in the example pool. Register
all relevant family IDs before using it for a holdout. Missing evidence or an
edition mismatch fails rather than silently substituting a different source.
The local generic config ships with no examples; the experiment config shows
the full working retrieval and analysis configuration.

## Mosquito introduction experiment

Use the English baseline from the user (SHA-256
`dbfad431dd9f3f96270910ec04a77a85025d3c37f1fbf043643dbc07d21f3c69`).
Do not put it, local example excerpts, prompts containing it, or candidate
documents into Git. The original Chinese article is not a generation input; the
embedded dictionary quotation and its gloss, dialect displays, metadata and
notes are frozen in the document and not supplied to the models.

```sh
nathanify rewrite-experiment "$HOME/Downloads/nathanification_translation_baseline.md" \
  --config config/rewrite/translation-mosquito-v1.yaml \
  --endpoint http://127.0.0.1:18088/v1 --repeats 2 \
  --workspace outputs/rewriting/mosquito
```

  The local run used `mlx-lm` 0.32.2 and the quantized model snapshot
  `50d427756c6b1b2fe0c0a10f67fbda1fc8e82c1b`. Retain that snapshot for a replay;
  an unpinned download of the model name need not resolve to the same weights.

All conditions share span protection, generation settings, and the independent
review prompt. A is ordinary copyediting; B adds author preferences; C uses a
fixed prose example; D uses a function-matched example; E uses exactly D's
example plus version 1 and version 2 analysis; F adds a diagnosis call and
deterministic diagnostic flags to E. D–E isolates the addition of analysis to
the supplied passage (not equal prompt length). E–F compares a package of
additional preparation and processing, not analysis alone. C–D changes both
the example and its selection method; one example in each condition cannot
establish an advantage for retrieval in general.

Repeat the command with the same input, plan and backend to resume. Use a new
settings seed or workspace to start a fresh experiment instead of accidentally
reusing calls. `private/` records input hashes, configuration, exact prompts,
retrieval, model outputs, fidelity results, timing, reported token counts and
cost (null if not provided). A failed candidate is withheld; its raw response
and any reconstructible proposal remain auditable there. Mock runs are not
eligible for blind review. Share only the local `review/` directory with the
author: it has the complete candidates, diffs, and a randomized review order.
Keep `private/blind-key.json` closed until feedback has been recorded.

An optional recovery comparison reuses the archived generation and diagnosis
calls rather than prompting for replacements. Run the exact experiment command
again with `--recover-from path/to/original/session`. Invalid individual
paragraphs are restored to the baseline and documented, and the entire
reconstructed candidate goes through the same fresh fidelity review. A missing
or invalid set of paragraph IDs still fails as a whole. Keep this replay
separate from the strict run; its candidates measure a different release policy.
For ordinary rewriting, set `recover_blocks: true` to use the same recovery
policy without a prior session.

The separate `--surface` experiment makes the exact forms visible and expects
them in the output, instead of asking the model to copy placeholder IDs. The
same protection is enforced by remasking after generation. It also tells the
editor when a lead-in is followed by fixed material. Use `--model` to record a
different model in a distinct session; do not pool these feasibility probes
with the main A–F comparison.

```sh
nathanify rewrite-feedback path/to/session candidate-opaque-id \
  outputs/my-decision.yaml
```

The feedback YAML needs `decision` (`accept`, `modify`, `reject`, `defer`).
Add separate `scholarly_fidelity`, `expository_quality`, `authorial_fidelity`,
`reason`, and `proposed_change` fields as appropriate. A stronger scholarly
verdict requires a separate source check; a stronger authorial verdict
requires author judgment.

## Current limits

The input unit is one short section, with preserved paragraph slots. Sentences
can be recombined inside a slot, not moved between slots; structure, examples
and apparatus are deliberately left alone. The Markdown recognizer is
conservative rather than a full Pandoc parser. Unmarked Latin transliterations
and atypical layouts require explicit `lock_blocks` patterns or markup such as
code spans, plus human review. Masks cannot protect what surrounding syntax
does to an otherwise unchanged quotation or reconstruction. Section planning,
cross-section terminology, semantic checks for attachment and scope, and
parallel scheduling of independent sections are next priorities, not capabilities
claimed by the current system. LaTeX needs a separate lossless document adapter.

The first comparison found that edits can pass a semantic check while degrading
grammar or punctuation. Conversely, a release produced by restoring invalid
paragraphs may just be the baseline. Report viable revisions and distinct
outputs as well as verification pass counts. A useful next comparison should
measure the burden of the generation interface separately from the value of
retrieval and test a reviewer able to recognize added or reassigned evidence.

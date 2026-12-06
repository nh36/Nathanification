# Argument analysis for editorial revision

Give every paper its own edition-bound argument map. The map records the question, evidence, claims, reasoning and order of exposition. It can be read independently of a style diagnosis and so gives the author a way to challenge either the reading of the argument or the proposed edit. Start with one consequential sequence, as in the [hay review](HAY_REVIEW.md). The [published readings](PUBLISHED_READING.md) compare how the same dimensions work across papers. The [corpus audit](AUDIT.md) identifies which aggregate observations can be reproduced.

The [publication register](catalog/README.md) tracks work identity, edition and reading coverage. The [model-assisted workflow](WORKFLOW.md) uses the [function-indexed precedents](precedents.yaml) to propose and verify changes. The [decision record](feedback-template.yaml) captures responses to interpretations and proposals. The [evaluation](EVALUATION.md) records the current passage exercise and the design for independent review.

Use the [common analytical standard](ANALYTICAL_STANDARD.md) and [dimension register](dimension-coverage.tsv) to distinguish mapped material from reviewed prose and other dimensions. The [publication dossiers](dossiers/README.md) provide work-level entry points; [comparative readings](MULTIDIMENSIONAL_READING.md) track practices across works.

The [version 2 prose standard](ANALYTICAL_STANDARD_V2.md) and [coverage ledger](prose-coverage.yaml) track the linguistic layer separately. See [source-first QA](QUALITY_ASSURANCE.md), [revision witnesses](REVISION_READINGS.md), and the [small retrieval packet](RETRIEVAL_REVIEW.md) for distinct kinds of evidence and practical use.

## Per-paper workflow

1. **Identify the edition.** Record the author order, genre, venue and edition link. Hash the exact source. Use printed pages for publications (counting from page one when the supplied advance PDF is unnumbered) and source lines for Markdown. Use a short locating cue with each range. Record missing or damaged source components in the reading.
2. **Inventory the form.** Run the Markdown inventory when a manuscript source is available. For PDFs, check headings against the page images and mark running heads, tables, examples, captions, bibliography and footnotes as such. Start with the paragraph and preceding or following paragraphs when identifying a passage's function. A heading count can locate a question for the reader. Whether the section earns its place requires reading.
3. **Map the argument before proposing edits.** Assign separate nodes to forms or attestations, their philological interpretation, and the historical account they may support. Record the rival account in terms its proponent would recognize. Map the grounds for each main claim, including auxiliary assumptions about manuscript hand, dialect, chronology, textual independence and alternatives. State where the strongest rival makes the same predictions. Record the result the paper actually reaches and any conditions still in force.
4. **Read the presentation.** For each major move, locate the question or claim, the evidence the reader is given, the inference the reader is expected to make, and the transition to the next move. Inspect paragraph development, headings, evidence placement, treatment of earlier scholarship, scope of uncertainty, notes, and the opening's relation to the ending. Check whether a note carries a warrant that the reader needs in the main argument.
5. **Compare before attributing.** Use a publication with a comparable task and a comparison by another historical linguist where possible. Record venue, genre, topic, audience, co-authorship and date differences, and look for a counterexample in Nathan's work. Mark whether the case rests on a declared preference, a recurring practice in the sample, a disciplinary convention, or an unresolved attribution.
6. **Submit changes for review.** For each proposal give the draft anchor, reading, publication precedent, proposed prose or operation, and its consequences for evidence or scope. The author can mark the reading and the change separately as accept, modify, defer or reject. Review a small set of changes first. For an accepted revision, update edition anchors and diff the argument map. Check that the hypotheses, supporting examples, names, citations and scope have survived any structural move. Record a change to the argument as a scholarly decision.

## Record format

The numbered YAML format is checked by `map-check`. IDs identify the same argument elements across revisions where their roles remain stable.

| Field | Role |
|---|---|
| `source`, `review` | Exact edition and SHA-256, metadata, reading method, reviewer and review state. |
| `anchors` | Inclusive page or line ranges with a locating cue. |
| `nodes` | Attributed question, claim, hypothesis, evidence, warrant or limitation, with a stated status and anchors. |
| `steps` | Premises, target, relation, explanation and anchors. For `requires` the target requires the listed premises. The premises motivate, support, challenge, qualify or predict the target for the other relations. A step says whether the link is explicit in the paper or a reviewer inference. |
| `sequence` | The order in which the source presents the material and what each move does. |
| `opening`, `ending`, `opening_to_ending` | Questions and claims promised and delivered, and how the commitments change. |

For a fresh paper, copy a record with the same locator kind and replace its content. Quote text containing commas in inline YAML mappings. Use a separate record if compare-and-review requires keeping both published and revised editions in view. Page ranges and their exact interpretation require review against the PDF. For Markdown, the checker verifies the edition hash and that each cue appears within the stated range, ignoring whitespace differences. Graph validation checks identifiers and references. Inference and philological correctness require the source reading.

```sh
python -m src.cli architecture path/to/paper.md
python -m src.cli map-check editorial/maps/hay-canterbury.yaml
python -m src.cli map-check editorial/maps/hay-canterbury.yaml --source path/to/pinned/DRAFT.md
```

The Markdown inventory includes source lines, headings, direct child sections, directly contained blocks, empty parent sections and footnote references and definitions. A parent counts as empty when its first child arrives before any recognized content block. A table or quotation can make it structurally nonempty while leaving it without orientation for the reader. Inventory coverage is CommonMark with pipe tables and conventions for Pandoc front matter, captions and footnotes used in the pilot. Review grid tables, custom directives and other extensions against the rendered text.

## Close-reading instructions for an LLM

> Read the pinned source alongside the structural inventory. Supply the argument map and identify the strongest alternative account. Distinguish the words recovered from a text, the editorial reading of those words, and the linguistic inferences drawn from them. Identify which claims the author, an earlier scholar or you are making. Give a source location and short cue for each important step. Mark each step explicit or inferred by the reviewer. Explain what would change your reading. Then give passage-level suggestions, each with a comparable published passage, a counterexample or confound if relevant, and the claims or qualifications the draft must preserve. Retain the source's forms, witness distinctions, acknowledgements and degrees of confidence. Leave doubtful readings open.

The supplied maps are Codex close readings for author review. The CLI inventories and checks records locally. Running it makes no model call. Use the same instructions and evidence standard on each paper so later readers can compare the interpretations and revise individual map entries.

For comparison with the hay branch's editorial corpus, use its `sections` and `readings` to locate material for `sequence`. Its `arguments` identify candidate nodes and prerequisites. Check each against the original before assigning a relation, judging its evidential status or deciding whose inference it is. Carry over folios or line ranges only after checking that they identify the edition recorded in the map. [Germanic corpus schema](https://github.com/nh36/caprWIP/blob/c0d41cdb59a0e7d2de7f53cf7871c2f00bf58288/Germanic/articles/hay/research/editorial-corpus/SCHEMA.md)

## Nathan's declared preferences

- Parent sections should have substance before they divide into child sections.
- Subdivide sparingly. Use additional headings when they help readers return to genuinely distinct stages of reasoning or bodies of evidence.
- Nathan increasingly wants the argument to carry itself through continuous prose. Prefer paragraph transitions that state why the next move follows when they can do that work satisfactorily.

These are editorial instructions for current work. Comparison with publications tests where the preferences fit the task and where headings still help. The sample leaves the magnitude and timing of any historical change open.

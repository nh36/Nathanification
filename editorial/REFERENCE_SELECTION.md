# Reference selection v1 — prepared, not submitted

Does selecting authentic reference prose by subject or argumentative function
improve on the fixed corpus or a seeded draw? The [Hay replication](HAY_IMITATION.md)
supports direct imitation as the provisional core method. This trial tests
reference selection, not the usefulness of transmitting literary analysis.

## Targets and controls

The three passages were drawn from AI-assisted drafts in `nh36/caprWIP`
and were not targets in the earlier controlled comparisons. They give the
model three different jobs: weigh evidence for a historical inference,
evaluate a reconstruction against rivals and exceptions, and make a
methodological argument in continuous prose. By agreement, the technical
CAPR target is Germanic reconstruction, not Chinese historical phonology.
The two CAPR targets test transfer to a monograph, not to a new language family.

| Set | Function | Pinned source (inclusive lines) | Words |
|---|---|---|---:|
| T1 | Hay: independent evidence for interpreting retained hiatus | `Germanic/articles/hay/DRAFT.md:171–175` at `0391bbef78a7e81a42ecb3bba8036faff59e1f11` | 330 |
| T2 | CAPR: diagnose nonhigh syncope with attested derivations, rivals and exceptions | `Germanic/docs/assembly/capr_book_draft_alpha_01.md:6439–6493` at `8e801227698ddd19bfc63addacd13185451e1c90` | 411 |
| T3 | CAPR: relate reproducibility to historical judgment and introduce the book's argument | `Germanic/docs/assembly/capr_book_intro_alpha_01.md:67–77` at `8e801227698ddd19bfc63addacd13185451e1c90` | 358 |

Full source and exact target SHA-256s are in the local `reference-and-preflight.json`.
Three targets × four conditions give twelve requests. For each target,
only the reference corpus changes: `gpt-6.2-astra`, `reasoning.effort=low`,
3,500 maximum output tokens, `store: false`, the direct-imitation instructions
and their scholarly preservation requirements all stay frozen. Presentation
uses the same reference-work and target delimiters; no surrounding manuscript
context, dossiers, planning, repair or verification calls are included.

## Reference selection

| Condition | Procedure | T1 words | T2 words | T3 words |
|---|---|---:|---:|---:|
| A — Fixed | Exact successful four-work reference rendition, including its original extraction quirks | 10,056 | 10,056 | 10,056 |
| B — Random | One seeded draw shared across targets, from a ten-window pool of sole-authored publications | 10,097 | 10,097 | 10,097 |
| C — Topical | Match historical phonology and philology for T1, reconstruction and sound change for T2, disciplinary history and chapter-scale exposition for T3 | 10,203 | 9,919 | 9,879 |
| D — Rhetorical | Match evidence versus possible reading for T1; rival derivations, diagnostic witnesses and counterexamples for T2; methodological warrant and scope for T3 | 9,826 | 10,434 | 9,882 |

[The selection register](reference-selection-v1.yaml) gives each new passage's
publication, PDF checksum, printed range, exact layout range and, for C and D,
its role in each corpus. D draws on existing argument maps and dossiers: for
example, the *Contextual semantics* dossier separates an admissible reading
from diagnostic evidence for it; the Proto-Kuki-Chin dossier distinguishes
witnesses that can discriminate between reconstructions from weaker cases.
These are selection guides. Only the published prose enters the prompt.
C uses the closest available topical and genre matches, not a Germanic-only
corpus. Across arms some publications recur, but no target has two
identical corpora. This compares the assembled strategies; it does not
independently estimate effects of every overlapping work, topic or passage.

For B, sort the ten eligible window IDs and shuffle with Python
`random.Random(20261208)`. In order, take each window that fits the
10,500-word upper bound and stop once the total reaches 9,500. The draw
was `fire`, `contextual`, `mongolian`, `mirative-method`, `scholarship`.
This randomizes continuous windows chosen for quality, not locations
uniformly over the author's bibliography.

New excerpts retain sustained runs of exposition across paragraphs. Checked
PDF ranges exclude page furniture, standalone notes and selected tables
and long quotations; original examples and short, integral quotations can
remain. The local build records the `pdftotext -layout` version and exact
rendition checksums. It checks for corrupt text and repeated runs of 24
normalized words across works within each new corpus; this caught authorial
self-reuse in two methodological passages, which was omitted from D.
An 18-word screen found no verbatim overlap between the reference inventory
and the three pinned source files or their ancestral versions at the same
paths in the local checkout (109, 161 and 12 unique witnesses, respectively).
Preparation also screens the targets against the prior controlled trial
targets. These checks, together with the publication choices, exclude known
overlapping material but do not prove the absence of paraphrase or overlap
with untracked drafts.

## Preview and run from Terminal

The bundle is already staged under `outputs/rewriting/reference-selection-v1/`.
To rebuild offline on a checkout with the same local witnesses and the frozen
Hay inputs, run `.venv/bin/python -m scripts.prepare_reference_selection`
from the repository root; the command refuses to replace an existing bundle.
Preview the staged bundle without a credential:

```sh
cd "$HOME/Code/Nathanification"
env -u OPENAI_API_KEY .venv/bin/nathanify rewrite-prepared --reference-selection
```

The preview should show **12 requests** and a **$19.815700** reservation.
An offline `o200k_base` estimate for all twelve inputs is about 228,290 tokens
before API framing. Using the replication direct-imitation mean of 607 output
tokens per request gives approximately **$2.12** with standard input pricing
or **$2.57** if all input is charged at the 30-minute cache-write rate. At
the full output allowance those figures are **$3.51** and **$3.96**,
respectively. Cache hits may lower costs. The reservation instead uses
serialized UTF-8 bytes plus a framing margin, the higher cache-write rate,
and the full output allowance. **$19.82** covers that conservative local
reservation; it is neither an expected charge nor a provider-side spending cap.

Review the exact local `proposed-requests.json` and confirm the material is
cleared for transmission. Then replace `PASTE_PREVIEW_SHA256_HERE` with the
printed digest and, if you approve the ceiling, run this in your own
Terminal from the same directory (install `.[llm]` locally if the SDK is
missing; see the [API guide](REWRITING_API.md)):

```sh
(
  set +x
  unset OPENAI_LOG
  credential="$(cat "$HOME/Code/WtSOCR/work/openai-api-key")" || exit 1
  [ -n "$credential" ] || exit 1
  OPENAI_API_KEY="$credential" .venv/bin/nathanify rewrite-prepared \
    --reference-selection --max-usd 19.82 --approve PASTE_PREVIEW_SHA256_HERE
)
```

The launcher does not need a Copilot session. The run uses its own spending
ledger, does not retry, and refuses replay once `run/` exists. The `run/private/`
directory retains the approval record, provenance, per-request prompt and
reference body, full successful responses and replies with usage. An
interrupted or incomplete run retains its local records but publishes no
partial reading packet.

## Blinded review

Open `outputs/rewriting/reference-selection-v1/run/author-review.zip` when all
twelve generations have completed. It contains only `reading-copy.md`,
with three separately shuffled sets of five versions: the original and four
model outputs. Each reviewer should independently rank or tie the five within
each set, noting any changes to evidence, attribution or uncertainty, before
opening `run/private/blind-key.json`. Compare the preferences after unblinding;
report ties and substantive shifts, not just first choices. Three passages are
enough to guide the next trial, not to establish a general ranking of strategies.
Do not share the condition key or raw records as part of the reading packet.

Quantity, mixed selections, cheaper models, section size, manuscript
coherence and fidelity checks are subsequent experiments. The earlier
analytical work and unsuccessful experiments remain in place; no major
refactoring is part of this trial.

# API-based scholarly rewriting

The OpenAI Responses backend is the first hosted backend. Version 1 and 2
plans still use local inference; version 3 plans use independently
configurable editorial stages and natural prose by default. No fine-tuning
or publication-analysis campaign is required.

**Milestone status.** The live synthetic preflight succeeded with
`gpt-6.2-astra`. After separate clearance, the first three-target A–E run
produced five distinct candidates for private author review. Four changed
all three targets; one retained two original paragraphs after protection
checks. One replicate establishes feasibility, not a winning prompt.

## Credentials and synthetic preflight

From the repository root, install with `python -m pip install -e '.[dev,llm]'`.
Create a funded [OpenAI API project](https://platform.openai.com/settings)
and create a project key with permission to retrieve models and use
Responses. API billing is separate from a ChatGPT subscription. In Bash or
Zsh, enter the key without echoing it or putting it in command history:

```sh
printf 'OpenAI API key: '
IFS= read -rs OPENAI_API_KEY
printf '\n'
export OPENAI_API_KEY
nathanify rewrite-api-check --config config/rewrite/mosquito-openai-v3.yaml
```

If you already have an authorized key in a private, owner-readable file,
reuse that file instead of copying the key into this checkout or an `.env`
file. Run from the repository root with the path to your existing file:

```sh
(
  set +x
  unset OPENAI_LOG
  key_file="/path/to/existing/private/key-file"
  credential="$(cat "$key_file")" || exit 1
  [ -n "$credential" ] || exit 1
  OPENAI_API_KEY="$credential" nathanify rewrite-api-check \
    --config config/rewrite/mosquito-openai-v3.yaml
)
```

The key is passed only to the requested process and is not exported to your
interactive session. Use the same pattern for the benchmark or an approved
experiment. The credential's project is billed for the requests; confirm
that the project may be used for this work.

The command retrieves each configured model ID using that account and sends
one synthetic text-only Responses request per model. Use a new `--workspace`
to force a fresh synthetic request rather than reuse the local checkpoint.
The public [Astra model page](https://developers.openai.com/api/docs/models/gpt-6.2-astra)
lists `gpt-6.2-astra`; successful access in one project does not imply
access in another.
If unavailable, grant model access or set an account-verified model ID
and its pricing before proceeding. Configure stage overrides with
`operations.<stage>.model` and `.settings`; plan-wide settings are inherited.
Only supply settings the chosen model supports (for example, omit sampling
parameters for models that reject them at the selected reasoning effort).

## Run the prepared Hay comparison on your Mac

Run these commands yourself in Terminal. The launcher does not need a
Copilot session. From this checkout, install the optional SDK if needed
(`.venv/bin/python -m pip install -e '.[llm]'`), then preview the two
prepared requests without loading a key or making a network call:

```sh
cd "$HOME/Code/Nathanification"
.venv/bin/nathanify rewrite-prepared
```

Review `outputs/rewriting/hay-direct-imitation/proposed-requests.json`
locally. The preview verifies each body against its preflight hash and
prints the file SHA-256. The combined conservative reservation is
**USD 1.837200** for these inputs, within the **USD 1.84** pair limit and
the original **USD 3** envelope. These are local estimates at the
configured rates, not an API-side billing cap. The command refuses to
start if both requests do not fit under the limits.

After reviewing the material, replace `PASTE_PREVIEW_SHA256_HERE` with
the hash from the preview and run this block from the same directory:

```sh
(
  set +x
  unset OPENAI_LOG
  credential="$(cat "$HOME/Code/WtSOCR/work/openai-api-key")" || exit 1
  [ -n "$credential" ] || exit 1
  OPENAI_API_KEY="$credential" .venv/bin/nathanify rewrite-prepared \
    --max-usd 1.84 --approve PASTE_PREVIEW_SHA256_HERE
)
```

The key is not printed or copied into the checkout. The launcher sends
the two frozen bodies through the existing OpenAI Responses backend with
`store: false`. It makes no separate model lookup or retry. Keep the
original spending ledger in place at
`outputs/rewriting/hay-style-correction/trial/private/spend.sqlite3`;
each dispatch is reserved and recorded there.

Open **`outputs/rewriting/hay-direct-imitation/run/author-review.zip`**
or its unpacked `run/review/reading-copy.md`. All four passages are
shuffled and anonymously labeled. Keep `run/private/` separate until
review is complete: it holds the blind key, the approval record, and
each arm's `request.json`, full successful HTTP `response.json`, and
`reply.json` with token usage, request IDs, and estimated cost. An API
error is recorded in the ledger without its response body. If a request
fails or an output is incomplete, no four-way ZIP is published. Inspect
the local records before taking any further action; an existing `run/`
prevents accidental replay.

A future browser interface could run on loopback and reuse the same CLI
and backend. It would let you choose local manuscript and reference
files, a prompt plan, a model, and a spend limit, then preview the exact
transmission and require explicit approval before dispatch. The CLI does
not depend on that interface.

The [Hay baseline and replication record](HAY_IMITATION.md) documents
the author-approved results. The [reference-selection protocol](REFERENCE_SELECTION.md)
gives the Terminal commands and separate budget for the twelve-request comparison.

## Approve the exact material before running

The full English translation is the common read-only context, including its
embedded quotation. The separate Chinese article is not an input. The local
pool contains short excerpts and accompanying analytical material selected
from edition-pinned sources. Confirm rights and confidentiality for every
item in that pool and the translation before authorizing transmission. A
project key and a public bibliographic record do not supply that permission.
If permission is absent, use synthetic or expressly cleared material.

```sh
sample="$HOME/Downloads/nathanification_translation_baseline.md"
plan=config/rewrite/mosquito-openai-v3.yaml
nathanify rewrite-api-scope "$sample" --config "$plan" --repeats 1 \
  --review-copy outputs/rewriting/api-mosquito/material-to-review.json
```

This offline command prints the scope hash and witness locators. Keep its
optional review copy local. After reviewing the exact material and confirming
permission, create `outputs/rewriting/api-mosquito/authorization.yaml` yourself:

```yaml
provider: openai
permission_to_transmit: true
scope_sha256: <scope_sha256 from rewrite-api-scope>
```

```sh
nathanify rewrite-experiment "$sample" --config "$plan" --repeats 1 \
  --workspace outputs/rewriting/api-mosquito \
  --authorization outputs/rewriting/api-mosquito/authorization.yaml
```

The receipt binds source bytes, plan, templates, code, eligible resources,
conditions and repeat count. Re-preview and approve after any scoped change.
Repeat the same command with the same workspace to reuse completed calls.
After acceptable paragraph-level results, copy the plan and remove `targets`
to cover all editable paragraphs, or use `granularity: section` to generate
their prose jointly. A new plan needs a new receipt. Keep generation and
verification limits large enough for reasoning as well as visible output.

## Prompt construction and experimental controls

Human-readable fragments live under `src/prompts/rewrite/v1/`. Each operation
selects ordered `templates` and ordered `components` in the plan; an arm
can override either list and the model/settings without altering the
runner. The context components can be omitted, or replaced by a verified
comprehension/diagnosis if the plan deliberately tests that contrast. E
uses separate comprehension, diagnosis and retrieval calls; test a combined
comprehension/diagnosis by composing both fragments into the diagnosis
operation and listing just diagnosis and retrieval in `planning.E`. Use a
new plan and receipt for that comparison.

- **A:** ordinary copyediting, without author preferences, examples, or analysis.
- **B:** concise preferences. **C:** a fixed authentic excerpt.
- **D:** exactly C's prompt plus the matching analytical material.
- **E:** preferences, comprehension and diagnosis, followed by a retrieval
  plan that picks exact functional tags from the approved local pool.

The same model, context, generation settings and verification apply to A–E
in the supplied plan. C–D tests the addition of commentary, not equal prompt
length. E is a workflow comparison and does not isolate retrieval or extra
reasoning. The scorer prioritizes the chosen functions over topic and does
not search the entire corpus. Natural generation is unstructured;
verification and retrieval planning use native strict JSON schemas.
Deterministic preservation, independent scholarship and grammar calls,
one bounded repair, and restoration remain in place.

## Calibration and review

The checked-in synthetic benchmark has 24 labeled cases (correct reordering,
citations, modality, chronology, evidence, and more). It compares general
verification, a supplied checklist, and a short claim-and-evidence record.
Start with `--variant general`, then add the other variants in the same
workspace to preserve the spending cap. The expected labels are never
sent to the reviewer; checklist cases supply commitments, not the verdict.

```sh
python -m scripts.benchmark_openai_verifier --config "$plan" \
  --output outputs/rewriting/api-verifier --variant general
```

Compare the independently prepared positive controls and record false
alarms, misses, abstentions and malformed/incomplete returns separately.

In the first live `gpt-6.2-astra` calibration, all three variants flagged
all 12 seeded errors. Of 12 legitimate revisions, the general prompt
flagged six, the checklist flagged one, and the claim-and-evidence variant
flagged two. All 72 replies were usable; none abstained. This single
synthetic run favors a short checklist for the next comparison, not
automatic acceptance. In particular, all three variants falsely flagged
the same legitimate reformulation of an attestation.

`rewrite-review` combines finished sessions into a private ZIP: clean
documents, a consolidated Markdown reading copy, the baseline, separated
diffs, and summary verification for the changed blocks. The condition key
is outside the archive. Judge the prose before consulting that key. Write
`outputs/rewriting/decision.yaml`, for example:

```yaml
decision: modify
scholarly: Confirm that the wording preserves the scope of the conclusion.
expository: The transition is easier to follow.
authorial: Prefer the baseline opening.
```

Save it with
`nathanify rewrite-feedback "$session" "$label" outputs/rewriting/decision.yaml`,
where `$session` contains the `review/` directory and `$label` is the anonymous
candidate ID or `baseline`. A passed automatic gate means eligible for review,
not approval to publish.

## Privacy, audit and spending

Calls use the official SDK, the fixed public OpenAI endpoint, HTTPS,
`store=false`, no conversation state, no provider-hosted files, and no tools.
The client does not use environment proxies. Do not enable SDK debug logging
with private submissions. OpenAI says standard API content is not used to
train models unless the customer opts in; standard abuse-monitoring logs
can retain customer content for up to 30 days or longer in stated
exceptions. [Data controls](https://developers.openai.com/api/docs/guides/your-data)
document approved Zero Data Retention and Modified Abuse Monitoring and
their limits. `store=false` **does not** imply Zero Data Retention. No
extended prompt-cache retention or Batch uploads are enabled here.

Run records contain exact assembled prompts and hashes, template versions,
selected resources, SDK and model identity, response identifiers,
reported tokens including cached and reasoning tokens when supplied,
elapsed time, verification and repair. Configured standard rates turn
reported usage into **estimated**, not invoiced, USD. Before each paid
attempt, including retries, SQLite reserves a conservative amount based on
UTF-8 request size plus framing allowance at the highest configured
cache-write rate, and the maximum output budget.
Ambiguous failures retain that reserve. The limit is cumulative for calls
sharing one workspace ledger, not a provider-side guarantee; verify current
tariffs and billing. Cache reads and writes use their own rates when
configured; Astra's rate table covers both reported write lifetimes.
The first live ledger predated cache-write metering; its separate local
reconciliation accounts for the difference without changing the original
records. Account for that difference before spending from the same envelope.
Use one ledger for a single cost envelope and don't delete it to bypass
a limit. The SDK's implicit retries are disabled.

**First comparison to run:** one replicate of the three targets through
A–E, then inspect the blind text for real changes and manually check the
intellectual commitments. Replicate C/D only if the results are worth
judging; calibrate verification before letting machine passes shape any
release decision. Only then move to an introduction-level rewrite.

## Anchored manuscripts

Freeze the exact source, keep it outside the tracked tree, and confirm
that rendering the unchanged document produces identical bytes. For a
Pandoc manuscript, `pandoc_inline: true` makes simple `\emph{…}` and
`\textsuperscript{…}` spans, bracketed spellings, phonemic forms and
numbered references available to the protection scanner. Footnote
definitions and `: ` pipe-table captions stay read-only. Use
`lock_blocks: ['^: ']` to omit caption slots from generation entirely.
`literal_abstract: true` opts in to editing
the first paragraph of a two-space-indented literal YAML abstract; all
other front matter remains read-only.

Keep an approved, compact intellectual representation in
`manuscript_plan`, and include that component only in stages that need
it. `target_groups` partitions the ordered target IDs into individual
generation calls, while `context_radius` bounds each prompt and
verification to an editable-block neighborhood and its intervening
apparatus. Without a radius the whole source stays in context.
`enriched_conditions`, `commentary_conditions`, `preference_conditions`,
and `tasks` let comparisons change the model independently of the
authorial guidance. Set the verifier models explicitly when comparing
generation models.

For the `identified_scholarly_review` schema, include `v1/commitment-ids`
and supply `commitments` as a mapping from paragraph ID to a nonempty
mapping of commitment ID to description. The release check rejects missing,
duplicate and unknown IDs. Matching IDs does not imply a correct historical
judgment. Grouped generation still returns one paragraph per original
slot; propose paragraph splits, merges and movements separately rather than
changing their traceability implicitly.
`repair_protection: true` permits one focused repair of a deterministic
protection failure before restoring the original; a successful repair
still requires independent review.
With `verify_within_groups: true`, a failed reassembly check restores the
affected group, not unrelated groups. This setting still requires an
independent audit of the complete assembled document.

Use `v1/manuscript-plan` to read a separately cleared complete source and
`v1/manuscript-audit` for a final independent assembled comparison. Store
those calls with the editing ledger. Run the source project's exposition
validator and publication build in a separate staging checkout. Author
review, not the API verifier or a successful build, controls release.

### First complete manuscript run: Old English ‘hay’

The [source branch](https://github.com/nh36/caprWIP/tree/research/hay-canterbury-revision/Germanic/articles/hay)
was frozen at CAPR commit `0391bbef78a7e81a42ecb3bba8036faff59e1f11`.
The input SHA-256 was
`b7b84e68877aa7b0be34ff7564023b55f7cf3573fb5da26e1e4b5cb6f7b531ab`.
The public source is not the Nathanified review draft.

The focused comparison covered the opening, a technical comparison, and
the conclusion. It contrasted ordinary Astra editing with guided Astra
and guided Sol. Both guided arms used the same manuscript plan and four
edition-pinned examples, chosen for evidence provenance, testing a
diagnostic after a concession, separating refutation from its successor,
and distinguishing relative chronology from an unknown cause.
One replicate does not establish an authorial preference. The guided
drafts usefully separated what a spelling attests from what stem history
it can establish. The audit also found places where sharper prose raised
the force of the underlying claim. A failed reassembly check in one arm
exposed the cost of restoring unrelated edits; restoration is now
configurable by group.

The full draft used Sol for generation and grammar and Astra for planning
and localized scholarly verification. It changed 51 of 64 eligible text
slots. All 30 exposition anchors survived, and the baseline and revised
PDF builds reported zero unresolved internal references. The final
assembled audit led to four localized corrections, independently checked.
The author rejected the draft: the voice was unrecognizable, and the
prose relied on artificial contrast, explanatory colons, and dense
sentences. Preserve it as a negative witness, not an authoritative
revision. Passing the technical checks did not establish authorial fidelity.

The comparison, production run, and follow-up work cost an estimated
**$11.32** against the $12 cap. Production alone cost about **$6.29**.
These are estimates from reported usage and configured tariffs, not
invoiced amounts. The manuscript, reading copies, diffs, exact prompts,
and blind key are not in this public repository. To review the prose in
ChatGPT, attach the private revised PDF or Markdown directly; a local
filesystem link in a chat message does not attach the file.

### Corrective passage trial

The prompt audit found that the first trial used four short guided
examples, selected for argumentative function, and never called the
existing rhetorical-negation detector. The prompts lacked concrete
readability objectives and independent stylistic review. Initial
generation accounted for about $1.21 of the $11.32 total; scholarly
verification alone accounted for about $7.59. Some awkward phrasing was
inherited, some was introduced, and some was restored for protection or
verification reasons. None of those mechanisms judged authorial voice.

`scripts.run_style_trial` uses the `v2` templates for a bounded
comparison. Sol edits the same short passages with cumulative guidance:
ordinary readability editing; a fixed continuous published reference;
explicit author preferences and negative examples; and scoped analytical
guidance. Analytical guidance is for deciding what to say, not for
choosing the prose's vocabulary. The trial permits paragraph splits and
merges, runs deterministic diagnostics before and after editing, and
has a separate style/readability review. Diagnostic hits are candidates
for review, not bans on substantive negation, contrast, or qualification.
Use only a separately authorized, hash-pinned scope and a new ignored
output directory. Review the anonymized prose before opening the checks;
keep the condition key and exact API records private.

Across three passages, all 12 drafts removed the flagged dense sentences
under the heuristic, including the ordinary-editing controls. Eleven
drafts had exact protection discrepancies, including repeated protected
forms, markup substitutions, or changed citation grouping. The only
draft to reach scholarly review shifted the scope of an uncertainty
and failed that review. Neither held-out generic transformation cleared
both independent verification and exact protection, so no recovery was
attempted. These results show locally promising readability changes,
not authorial superiority or release-ready prose. The 29 calls cost an
estimated **$0.96**, including about $0.40 for passage generation and
$0.50 for style review. Astra was used only for the two generic controls.
Keep Sol as the short-passage baseline; resolve the protection and
review problems and obtain direct author judgments before any further
paid comparison or manuscript-wide revision.

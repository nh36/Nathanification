# API-based scholarly rewriting

The OpenAI Responses backend is the first hosted backend. Version 1 and 2
plans still use local inference; version 3 plans use independently
configurable editorial stages and natural prose by default. No fine-tuning
or publication-analysis campaign is required.

**Milestone status.** The SDK integration and comparison were exercised with
synthetic test doubles. The mosquito plan resolves its exact baseline, three
target paragraphs and two edition-pinned local excerpts. No live requests
were made: this environment did not have `OPENAI_API_KEY`, and transmission
of the experimental materials has not been separately cleared. There are no
API-generated candidates, author packet, measured usage figures, or
calibration results to report for this phase.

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

The command retrieves each configured model ID using that account and sends
one synthetic text-only Responses request per model. Use a new `--workspace`
to force a fresh synthetic request rather than reuse the local checkpoint.
The public [Astra model page](https://developers.openai.com/api/docs/models/gpt-6.2-astra)
lists `gpt-6.2-astra`; the plan proposes it, not guaranteed access to it.
If unavailable, grant model access or set an account-verified model ID
and its pricing before proceeding. Configure stage overrides with
`operations.<stage>.model` and `.settings`; plan-wide settings are inherited.
Only supply settings the chosen model supports (for example, omit sampling
parameters for models that reject them at the selected reasoning effort).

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
`rewrite-review` combines finished sessions into a private ZIP: clean
documents, a consolidated Markdown reading copy, the baseline, separated
diffs, and summary verification for the changed blocks. The condition key
is outside the archive. Judge the prose
before consulting that key. Use `rewrite-feedback` to record separate
scholarly, expository and authorial judgments. A passed automatic gate
means eligible for review, not approval to publish.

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
UTF-8 request size plus framing allowance and the maximum output budget.
Ambiguous failures retain that reserve. The limit is cumulative for calls
sharing one workspace ledger, not a provider-side guarantee; verify current
tariffs and billing. Estimates do not model separate cache-write fees.
Use one ledger for a single cost envelope and don't
delete it to bypass a limit. The SDK's implicit retries are disabled.

**First comparison to run:** one replicate of the three targets through
A–E, then inspect the blind text for real changes and manually check the
intellectual commitments. Replicate C/D only if the results are worth
judging; calibrate verification before letting machine passes shape any
release decision. Only then move to an introduction-level rewrite.

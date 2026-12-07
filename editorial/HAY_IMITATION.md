# Hay direct imitation: baseline v1 and replication

On 7 December 2026, the author and his reviewing assistant independently
preferred `075cfc8aa2f48e52` before opening the condition key. Both preferred
it to the ordinary Astra edit, the original, and the previously rejected
Nathanified revision. The key identifies it as **direct imitation**. This is
the first substantial author-approved positive example of Nathanification.
It is one result on one passage, not evidence of a general success rate,
and the comparison does not isolate the reference corpus from the change
in instructions.

## What worked in the preferred version

The direct-imitation version gives **scholars, forms, and historical
processes** the grammatical work. It opens with the scholars and the
orders they propose. Each position carries its own citation instead of
leaving a joint citation at the end of the comparison. When the passage
turns to the evidence, the noun class and then the actual forms become the
subjects of claims. It introduces the technical label for the stem just
after explaining the phonological environment that warrants it, using
the author's first person to mark the definition rather than an
impersonal naming formula.

It gives the **evidence its own paragraph**. The comparative forms lead,
their value is qualified in the same sentence, and the inflected forms
then supply the source of an analogical extension. A separate conditional
sentence makes the contrary ordering predict a different regular
outcome. The control conveys that contrast too, but packs it into the
same paragraph as the explanation of the noun class. The preferred
version is longer (422 versus 382 whitespace-delimited words, both
in four paragraphs); it spends those words distinguishing the observed
forms, the inference from them, and the explanation that follows under
each ordering.

The last two paragraphs separate **regular development from the proposed
analogical repair**. Under the two orders the preferred text gives the
predicted developments in sequence, then names the scholars who propose
stem replacement and explains what their proposal implies for the
comparison. The conclusion drawn from that proposal is explicitly
conditional on replacement being necessary. The disputed starting
reconstruction then limits that inference and motivates the next
section. The control is a readable compression, particularly in its
short final paragraph; the preferred version gives the qualification
something specific to qualify. These are observations about this pair,
not new prompt rules or a verification of the linguistic claims.

## Frozen local record

`outputs/rewriting/hay-direct-imitation/baselines/v1/` contains an exact
local copy of the submitted request pair and the four-work reference
rendition, both full Responses API bodies and outputs, the usage/reply
records and the two matching spending-ledger rows. It also holds the
approval and author decision, the original review ZIP and blind key,
and `manifest.json` with SHA-256 for each archived artifact. The request
format, prompts, reference, and model settings are unchanged. Both arms
used `gpt-6.2-astra`, low reasoning effort, a 3,500-token output cap and
`store: false`. There were no additional generation or verification calls
in that comparison.

| Arm | Input tokens | Output tokens | Estimated cost from reported usage |
|---|---:|---:|---:|
| Direct imitation | 20,794 | 807 | $0.239670 |
| Ordinary edit | 774 | 734 | $0.035552 |

The direct call reported 20,519 input tokens written at the 30-minute
cache rate. Total estimated cost was $0.275222; these are not invoice
amounts. Scope, text, provider request IDs, and full usage are kept local.

| Local artifact | SHA-256 |
|---|---|
| `manifest.json` | `eb409c8042d4071c4467775a9ca52319583467023845e5310c11d7b746a373e2` |
| `proposed-requests.json` | `c62495e0b974f61e759c2bf3942d8b34f69fde7320e3d3ab5ef81c4ee5d672d7` |
| `authentic-reference.txt` | `e6cdb92ab9e709d0ee471e5dc87f12b379b14e216093a496b27406ca5d5b57be` |
| `direct-imitation/output.md` | `a56d11063966b15d7a64751e82389daad988482ebdc7ea0b44a40a1b9d58b99c` |
| `ordinary-edit/output.md` | `72515e39e37b8794255c5a3937a2ee00c6ebd4749cd45e451ec2ebdb7bed5845` |

## Replication v1 — prepared, not submitted

Four new passages from the same pinned manuscript test different uses
of the method. Each passage receives one direct imitation and one
ordinary edit. The only change to each frozen request is its target
text; even the target delimiters and the order of the reference
material stay fixed. No dossiers, planning calls, repairs, or
verification calls are included.

| Set | Function | Source blocks | Words | Estimated reservation, both arms |
|---|---|---|---:|---:|
| P1 | Philological evidence | p17 | 207 | $1.794120 |
| P2 | Historical derivation | p56–p57 | 232 | $1.809200 |
| P3 | Competing scholarly explanations | p119–p120 | 354 | $1.838560 |
| P4 | Conclusion | p127–p128 | 299 | $1.824880 |

Approximate input counts from `o200k_base` put the batch at **$0.92**
with uncached input and the baseline's observed output lengths,
or **$1.80** with uncached input and all eight outputs reaching their
token caps. If every direct input were charged at the 30-minute
cache-write rate and all outputs reached their caps, the estimate
would be **$1.96**. The launcher's conservative reservation is
**$7.266760**; it assumes a byte-based input bound and the higher
cache-write rate. This requires a separate user-approved ceiling
(for example **$7.27**) and does not draw from the original $3 ledger.
The ceiling is local and estimated, not an API billing guarantee.

The prepared payload is local at
`outputs/rewriting/hay-direct-imitation-replication-v1/proposed-requests.json`.
The offline preparation module `python -m scripts.prepare_hay_replication`
checks the manuscript and baseline archive before staging the requests.
It refuses to replace an existing replication directory. Preview the
already prepared bundle from the repository root:

```sh
cd "$HOME/Code/Nathanification"
.venv/bin/nathanify rewrite-prepared --replication
```

After reviewing the exact local requests and approving the separate
budget, substitute the printed SHA-256 and run this from the same
directory in your own Terminal:

```sh
(
  set +x
  unset OPENAI_LOG
  credential="$(cat "$HOME/Code/WtSOCR/work/openai-api-key")" || exit 1
  [ -n "$credential" ] || exit 1
  OPENAI_API_KEY="$credential" .venv/bin/nathanify rewrite-prepared --replication \
    --max-usd 7.27 --approve PASTE_PREVIEW_SHA256_HERE
)
```

The packet will be written to
`outputs/rewriting/hay-direct-imitation-replication-v1/run/author-review.zip`.
It contains four sets, each with three anonymously labeled texts: the
original and both model outputs. Each reviewer should independently rank
or tie the candidates within each set and flag unacceptable shifts of
evidence, attribution or uncertainty before consulting the blind key.
Report the two rankings separately, by passage, including ties and
failures. The blind key, per-arm request/response/usage files and dedicated
ledger are in `run/private/`. An interrupted run retains its logs and
does not replay or publish a partial packet.

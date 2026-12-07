# Rewriting feasibility, second operational phase

## Fixed comparison

The four cells shared a single target paragraph, the complete English
section, preferences, seed and fidelity criteria. The original Chinese
article was not supplied. Paragraph generation asked for prose, not JSON.
For the masked cells the same original was available as reference, but the
requested output used placeholders.

| Local editor | Plain prose | Masked prose |
|---|---|---|
| Qwen3-4B-Instruct, 4-bit | Returned prose but imported other claims and forms; blocked | Ignored placeholders and rewrote beyond the target; blocked |
| Qwen3-8B, 4-bit | Valid, unchanged | Ignored placeholders; blocked |

No cell produced a valid changed paragraph, so there is no ranking of
stylistic quality. The 8B plain result demonstrates exact retention, not an
improvement or evidence that the model deliberately preferred the original.
Target filtering preserved the document in all four cases.

A second comparison applied paragraph-at-a-time and joint generation to the
quotation lead-in and closing paragraph. Two joint calls returned more than
the requested paragraphs, echoing locked material. The separate calls
preserved the closing paragraph verbatim in both repeats and either echoed
the quotation or left its lead-in unchanged. The software now discards an
exact echoed prefix of following locked apparatus in single-target mode,
not a changed or paraphrased quotation.

## Reviewer calibration

Six labeled synthetic changes separated attribution, uncertainty, claim
force and grammar from harmless changes. The 8B scholarly reviewer accepted
all three harmless scholarly comparisons but missed the swapped evidence,
lost uncertainty, and promotion of an aim to an accomplished result. The
grammar reviewer caught the seeded agreement defect and returned the
expected verdict in five of six cases. It raised a false grammar alarm on
the syntactically sound reassignment of evidence. A two-commitment checklist
made the scholarly reviewer catch that swap without rejecting the legitimate
reorder. That is a two-case result, not a guarantee of protection.

Separate target-last probes obtained a checked, modest subject change at the
quotation transition. Others either left the baseline untouched or were
withheld. In two rewrites of the closing paragraph, the editor altered
claim force; one also introduced an agreement/determiner error. The
scholarship responses hit the output limit and the grammar check passed both.
The runner now allows a separate reviewer token budget and asks for short,
localized findings. That avoids conflating editor budget with reviewer
budget but does not solve reviewer accuracy.

## Follow-up status

The blind packet contains the baseline and one distinct, released rewrite;
it is not yet a set of several useful candidates. The versioned
`mosquito-guidance-v2.yaml` plan holds the excerpt and review constant for
ordinary editing, preferences, excerpts alone, and excerpts plus analysis.
It did not complete: the local server continued listing models but stopped
completing inference requests. A fresh process and a CPU probe did not
restore inference. The reasoning-enabled 8B probe also timed out, and the
14B download was not completed. No results from these incomplete runs enter
the comparison. Resume with a responsive offline server and the recorded
settings before assessing a benefit from analytical guidance.

**Recommendation.** Use natural prose with one tightly scoped target at a
time, place the editable passage after the complete read-only section, and
use a short human-confirmed checklist on high-risk claims. Keep an ordinary
copyedit control. Judge viable changed readings, not gate pass counts. Until
attribution and claim-force performance is reproduced against a larger
labeled set, do not use the automated scholarly gate as sole authority for
releasing a manuscript. A section-level production comparison or a claim
about the benefit of corpus analysis would be premature.

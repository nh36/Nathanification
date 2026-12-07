# First rewriting experiment: failure inventory

This is an audit of the twelve archived generation responses, the strict
proposals and fresh-context checks, and the recovery replay. Original records
remain unchanged. Counts refer to runs, not distinct texts, and failure
categories can overlap.

| Observed failure or outcome | Runs | Evidence |
|---|---:|---|
| Invalid JSON, truncation, or missing paragraph IDs | 0/12 | Every generation is readable and provides all six editable paragraph IDs. |
| Added placeholder occurrences | 3/12 | A-02 and both B runs extend the lead-in to the dictionary quotation with three foreign placeholder IDs, incorrectly drafting material across a locked boundary. |
| Whitespace-only interface violation | 3/12 | C-02 and both D runs add trailing line breaks to the lead-in. All five protected elements there remain in order; trimming the wrapper would preserve that paragraph. |
| Output drops the placeholder interface altogether | 4/12 | Both E and both F runs output surface text in all six slots. This is not evidence by itself that the underlying claims changed. |
| Demonstrable scholarly or documentary alteration in rejected raw text | 4/12 | Examples include replacing the cited modern reconstruction's authors with the historical dictionary, substituting a different rhyme group, weakening or dropping a citation, and replacing attested characters with romanization. This is distinct from disobeying the interface. |
| Clean rejection caused exclusively by moving intact items | 0/12 | The archive motivates a more flexible rule but does not show that order checking rejected a coherent reorder in these twelve runs. |
| Scholarly-verification error in a checked proposal | None established | The raw reassignment examples did not reach the semantic reviewer. The fresh reviewer correctly saw no established scholarly error in the unchanged or lightly punctuated proposals; its verdict was not a grammar or quality judgment. |
| Grammatical regression after release | 6/12 after recovery | A plural attribution received a singular verb; two of these runs also added punctuation at a note marker. The six runs reduce to two distinct changed documents, neither an improvement. |
| Unchanged, fully valid output | 1/12 strict | The first fixed-example run legitimately retains the original. This is not evidence of a beneficial intervention or proof the model deliberately chose restraint. Five additional unchanged documents after recovery reflect the fallback, not the same decision. |

The strict gate released two documents. Recovery released twelve but restored
every paragraph in four. The twelve responses do not isolate knowledge-base
quality from the difficulty of writing behind masks or completing a paragraph
without its quotation. In a separate focused probe, the same-model verifier
also passed a change from an aim to demonstrate to a statement of demonstrated
result; a separate English reading flagged a possible shift in force. The next
experiment should give the editor the complete section, remove output JSON
from the focused editing task, and test scholarly and grammatical review
separately.

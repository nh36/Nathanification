# Manuscript review with publication precedents

Use a pinned manuscript version. Give each proposed intervention an ID and produce a packet for the author to inspect before applying any changes. Keep versioned editorial artifacts alongside the author's controlled working copy or under the local ignored `outputs/`. The close-reading instructions and the [argument-map format](README.md#record-format) are shared with the publication project.

| Pass | Material supplied to the model | Deliverable |
|---|---|---|
| 1. Understand | Manuscript, references and evidence displays, with the structural inventory where available | Edition-bound argument map. Trace questions, attested forms, rival analyses, warrants, incompatible predictions, uncertainties and final claims. Establish the contribution in the manuscript's own terms. Record unavailable witnesses. |
| 2. Diagnose | Manuscript and checked map | Locate where the reader must supply a warrant, encounters a claim before the evidence needed to understand it, or encounters several headings for a single inferential move. Identify the effect at article, section, paragraph or sentence scale. State whether each diagnosis concerns accuracy, comprehension, or a declared or candidate authorial preference. |
| 3. Retrieve | Diagnosis and the passage's question, evidence, inferential function and scope | Select one or two argumentative functions from the index. Read the resulting source passages and neighboring paragraphs. Give the relevant similarity and the difference that limits transfer. If no good precedent is available, mark the gap. |
| 4. Propose | Current passage, diagnosis, source-backed precedents and the author's applicable decisions | Give a locally revised passage and, for structural decisions, an alternative outline showing where evidence and citations move. Provide the author's review packet, including the exact draft anchor, linked map nodes, and trade-offs affecting the reader or the scholarly argument. |
| 5. Verify | Original and proposed versions, source evidence, and their argument maps | Review the two versions independently of the style assessment. Check forms and glosses, witness identification and independence, citations and scope, coverage, negatives, relative chronology, modal force and competing accounts. Verify that a moved citation or note still supports precisely the claim it accompanies. Flag differences requiring a new scholarly decision and give a corrected proposal when possible. |
| 6. Record decisions | Author's responses and verification | Store decisions on readings and proposals independently. Apply only changes authorized for the current manuscript. Re-pin the accepted version, record new anchors, and compare the affected argument-map entries. A requested change in scholarly substance should be explicit in this comparison. |

A packet begins with the argument's opening question, central result and remaining conditions. For each proposal, record `proposal_id`, manuscript hash and locators, diagnosis, affected map nodes, source precedent with pages and limitations, existing and alternative arrangement or prose, verification result and open decisions. Include one proposal that retains an effective existing choice when the evidence supports it. A model can prepare the passes in separate contexts to reduce the chance that verification merely repeats its earlier interpretation. Preserve the retrieval results and version of the prompts and model with the packet for later comparison.

## Retrieve by argumentative function

```sh
python -m src.editorial.precedents relative-chronology
python -m src.editorial.precedents test-evidential-sufficiency --exclude-work hill-2007-aspiration
python -m src.editorial.precedents make-paragraph-hinge
```

[The index](precedents.yaml) links each precedent to either a reasoning `step` or a `passage` (an anchor in the argument map). Passage records describe what the presentation does from the reviewer's perspective, without treating that observation as part of the author's logical argument. Results give the edition, source hash, review state, and locator. Index order is editorial; there is no relevance score. Read the passage and its surrounding evidence before transferring the move. Match the kind of uncertainty or comparison involved. For example, the Ersuic case distinguishes primary from secondary vowels to assess apparent counterexamples, whereas the request case distinguishes correlated syntactic factors.

For an actual intervention, start with the claim the edit must preserve and the scale of the problem. Use the [small editor packet and worked retrieval cases](RETRIEVAL_REVIEW.md) to pair complementary precedents or record why none is needed. Do not assume that the first few results are the closest.

## Author feedback

Keep a separate entry for each decision. Copy [the record template](feedback-template.yaml) into the manuscript's review packet. Preserve Nathan's supplied reason verbatim if authorized, or link to a private source. A blank reason means none was supplied. Use `pending`, `accept`, `modify`, `defer` or `reject`. A modified decision records the actual correction or authorized wording.

A decision on a **reading** can change a map, close reading, comparison or precedent. Retain the previous record in version history and note which inference or attribution changed. A decision on a **proposal** is scoped by default to its passage and manuscript version. Acceptance can simply reflect the best option at that point. A group of similar decisions can motivate a hypothesis for future review. Promote it to an explicit current preference only when Nathan endorses that scope. Keep exceptions alongside the preference. The three stated preferences about sectioning and continuous prose are already recorded in the [editorial guide](README.md#nathans-declared-preferences). Individual decisions on the hay proposals remain pending.

## Representation across genres

Keep the existing map graph and reading sequence separately. So far they handle empirical distributions, conditional histories, reference-system proposals and replies. The cue and page range can identify a table cell, example number, note, quotation or appendix as precisely as the source allows. A reported hypothesis may have an earlier scholar as its attribution and an explicit relation may still be Hill's inference. Cite controls to judge whether a practice has wider currency.

For a book, start with the argument of the published volume and pin the same edition for chapter maps. Record the chapter's role in the book's larger question and precisely where an earlier chapter supplies a prerequisite. Evaluate cross-file node references and grouped dependencies after real book maps expose the need for them. A review can map a judgment of the reviewed work and the examples that warrant it. A reply can map shared ground, exact disputed scope and concessions. Preserve joint attribution for co-authored publications unless evidence establishes responsibility. The current schema has no cross-map references or separate evidence-locator type. Use precise page cues and a reading note while testing whether these additions are necessary.

The [evaluation](EVALUATION.md) measures source fidelity and usefulness at different stages. A structurally valid record earns no scholarly credit by itself.

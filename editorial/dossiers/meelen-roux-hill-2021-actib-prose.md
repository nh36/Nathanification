# ACTib optimization: make each result answer for the input it received

[Publication dossier](meelen-roux-hill-2021-actib.md) · [Edition-bound map](../maps/meelen-roux-hill-2021-actib.yaml)

**Witness and scope.** Joint ACM article by Meelen, Roux and Hill, article 7, pp. 1–11, SHA-256 `edc545d9506145d72de7c783be42427b0a81c03b6c0b75fd34395b113810824e`. Collective claims and linguistic choices are not assignable to individual authors here. Reported outcomes are not rerun in this reading.

## 7:1–7:4 · Preserve use value while reopening the component stages

- **Witness and attribution:** The introduction's account of the prior release, then the three subsections of the joint error analysis.
- **Intellectual relation:** Availability of a large annotated resource does not tell readers which data and labels are dependable. Metadata admitted because of an unrecognized header tag and metadata already labeled as text need different remedies. A label may be locally accurate for material that should never have been processed.
- **Grammatical realization:** Concessive subordination makes prior usefulness given; negative passives in the matrix describe checks that had not been made. The section plan is routine explicit navigation. In the diagnosis the grammatical objects move from preprocessed files to markers and tags, while effects falling through the system make earlier stages relevant to later outputs.
- **Progression:** Credit the existing resource → identify what was not evaluated → separate entry problems from splitting and tagging problems → move from the type of error to a viable remedy.
- **Counterfactual:** “The original tagger made many mistakes” puts the wrong agent in subject position for defects in the source XML and digitized text.
- **Transfer limit:** Audit which content entered the pipeline as well as what it did to that content. Do not read the strong local header-cleanup claim as a guarantee that the later cleanup had nothing left to remove.

## 7:4–7:6 · Refuse to turn two task-dependent comparisons into one winner

- **Witness and attribution:** The earlier tagset comparisons, Unicode versus Wylie and the controlled model configuration used with revised embeddings.
- **Intellectual relation:** A coarser inventory and a finer one serve different goals. Representation effects vary by inventory; different handling of a final separator and detached markers are proposed mechanisms, not universally tested effects. Stable model settings isolate a changed input package, not every component of that package.
- **Grammatical realization:** Contrastive clause structure puts the sign reversal between inventories in a position readers can notice. Conditional and modal frames limit what conversion order would affect. When the revised embeddings become the subject of the improvement, the nearby methodological clause supplies the common testing configuration, and the subsequent inference about segmentation is explicitly indirect.
- **Progression:** Establish competing user needs → compare the same representations in two tasks → trace how preprocessing can alter what counts as a token → specify the controlled model comparison and what actually varies.
- **Counterfactual:** “The neural tagger performs better because segmentation improved” converts an indirect inference into an isolated cause and omits the removal of noisy embedding inputs.
- **Transfer limit:** Label the metric and the test it comes from: the paper's component Global Accuracy statistic is F1 under n. 17. Do not carry it into the end-to-end analysis as ordinary accuracy.

## 7:7–7:9 · Use a concrete counterexample twice for two different jobs

- **Witness and attribution:** Nominal behavior of a temporal expression in §3.4, its reuse in §4.2, and the subsequent file-level cleanup.
- **Intellectual relation:** A phrase can function adverbially yet behave morphosyntactically like a noun. That discrepancy also explains a case where looking only at the immediately preceding tag cannot choose between homophonous case marks and converbs.
- **Grammatical realization:** The first concessive construction retains the discourse function but gives priority to morphosyntactic evidence for the tag. The second concessive construction gives the local rule its success before the matrix introduces failures; plural subjects and modal descriptions reopen the possibility of larger phrases and intervening material.
- **Progression:** Diagnose an ambiguity in the training labels → implement a tractable correction → test where its local assumptions stop → return those examples to guideline and training design → perform a final check at the file scale.
- **Counterfactual:** “Case marks follow nouns; converbs follow verbs” is economical but loses phrase edges and intervening items, precisely the distinctions for which the repeated example is useful.
- **Transfer limit:** Pass examples between method stages only with their changed purpose explicit. Treat the reference annotations as revisable evidence, not an absolute standard at every locus.

## 7:9–7:10 · Evaluate the complete workflow without widening its domain

- **Witness and attribution:** §5’s reconstructed inputs, manual alignment, reported scores, distribution plan and closing proposal.
- **Intellectual relation:** A model on prepared inputs and a pipeline that must recover token boundaries are not the same experiment. Formatting SOAS data as BDRC XML tests an interface but does not make the data a representative sample of the BDRC collection. Deliverables and improvements for a future treebank do not share an evidential status.
- **Grammatical realization:** Ordered process clauses describe how reference labels were removed and the input remade; clause-level causation explains how a segmentation problem can propagate to tagging. A terse aligned display gives each metric its own deliverable. The dissemination qualification places genre and period outside the demonstrated test rather than silently extrapolating.
- **Progression:** Explain why the component score is insufficient → define the whole-workflow test → present distinct metrics → inspect remaining errors → separate availability, transfer caution and future work.
- **Counterfactual:** “The resource is 97.29% accurate” would report the component result as end-to-end, while also ignoring the scope of the article’s held-out material.
- **Transfer limit:** For editorial evaluation alike, success in one component is not evidence of final-output quality. The [newspaper poster](barnett-et-al-2021-newspaper-ner-prose.md) shows a different response to segmentation problems in a different task and period, not a controlled replication of ACTib.

# Common analytical standard, version 1

[Dimension coverage](dimension-coverage.tsv) distinguishes bibliographic coverage, the quality of the actual reading witness, dimensions documented in the map, and close reading rechecked under this standard. Its rows include every existing map, including the separately classified reply, joint work, comparator and draft. The [publication register](catalog/coverage.tsv) remains the authority for work identity and coverage. A blank work ID means the reading unit is not separately registered, not that it has a new independent bibliographic identity.

For each dimension, carry over useful readings, locate the decisive source and neighbouring prose, and assess the claim against that evidence. Use shorter samples for a brief note, but account for each major argumentative turn in a long article. For a monograph, use chapter-level records for local claims and a book map for dependencies, recurrence, differences in competence or readership assumed, and how local outcomes feed the joint result. Keep edition comparison and intellectual development separate: one is change between witnesses of a work, the other is change across projects.

| Dimension | Evidence needed to assess it |
|---|---|
| Edition | Bylines, canonical citation, exact witness and hash, printed page or local locator, legibility and limitations. Record earlier versions separately; a new edition invalidates old page anchors unless checked. |
| Contribution | State what the work changes, what it does not settle and what would still stand if an optional account failed. |
| Inference; exposition | Distinguish logical dependency from presentation order. Test the strongest live alternative and explain the arrangement that makes the relevant contrast visible. |
| Passages; evidence | Read pivotal paragraphs in context. Locate the introduction of a form, witness, display or constructed example, then account for what readers can infer before and after it. Do not treat a list of cues as passage analysis. |
| Scholarship; confidence | Attribute earlier positions charitably. Record the premise retained or rejected, confidence at the point of use, and what could change the result. |
| Opening and close; apparatus | Compare what the opening promises and the ending actually delivers. Explain the work done by headings, tables, glosses, notes and appendices where present, including information readers would lose if a device were removed. |
| Paragraphs; sentences | Track topic and subject across adjoining clauses and across the paragraph boundary. Give concrete syntax, connective or lexical alternatives as analytic counterfactuals; describe what changes in agency, force, scope or navigation. Do not infer authorial habit from one occurrence. |
| Retrieval; connections | Index transferable moves at the scale at which they work; preserve their limits. Link comparable works and counterexamples, recording the chronology and confounds rather than declaring a general pattern from resemblance alone. |

The generated baseline uses `documented`, `mapped`, `anchored`, `indicated`, `indexed` and `held out` for observable evidence already present. `Unassessed` means no assessment under this standard is entered; it is not a claim that the feature does not occur or that old prose contains no useful remarks. `Reviewed` requires a linked, source-anchored reading in [dimension-reviews.yaml](dimension-reviews.yaml). It means targeted analytical work on that dimension, not final review of every paragraph. Record a justified absence in the linked reading rather than silently dropping a dimension. The stage can remain **map baseline** or **targeted review** without any record being labeled substantially complete: that judgment requires a reviewer to confirm that the account covers this work’s consequential moves at appropriate granularity, not a count of marked cells.

A **substantially complete** reading records an explicit completion judgment against version 1, with all dimensions reviewed and the edition SHA-256 that the judgment applies to. This is an assessment of the reading, not author approval or certification that the pinned witness is the version of record. A proof can support substantial provisional analysis; its edition status remains visible separately. On a witness change, recollate before renewing the completion judgment. Holdout exclusions take precedence over publishing a dossier with retrieval examples.

Start with the [dossier index](dossiers/README.md) to recover a reading by publication. Keep the argument graph canonical in its map, the edition identification in the register and map, and the precedent entries in their index; the dossier connects these while supplying the interpretive judgments they do not encode. The comparative synthesis is a separate resource, not a prerequisite reading order for using a dossier.

Regenerate from the checkout root after changes to maps, the catalog, or review links:

```sh
python scripts/audit_analysis_coverage.py editorial/dimension-coverage.tsv
```

When a new dimension changes what a good reading should capture, add it to the common standard and report rather than applying it invisibly only to newer publications. Use the audit to select earlier articles with strong substantive matches and examine contrasting passages before promoting a practice to editorial guidance. The [first targeted revisits](MULTIDIMENSIONAL_READING.md) show how the same standard applies to a 2006 article, a 2023 article and a chapter of a book.

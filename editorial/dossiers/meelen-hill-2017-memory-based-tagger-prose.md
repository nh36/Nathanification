# Classical Tibetan tagger: turn missing boundaries into a measurable intermediate task

[Publication dossier](meelen-hill-2017-memory-based-tagger.md) · [Edition-bound map](../maps/meelen-hill-2017-memory-based-tagger.yaml)

**Witness and scope.** Joint journal article by Meelen and Hill, printed pp. 64–89, SHA-256 `f6309778d8a6b98471eb5cf9f4e4e268255231f83bf6b6ae41ac1596dac68141`. The argument ends at 80 before the settings and full tables. Contributor roles in earlier corpus preparation are separate from prose authorship here. Numeric comparisons below concern reported tests; some Tibetan glyphs require the rendered display.

## 64–67 · Establish the prerequisite to the task readers already understand

- **Witness and attribution:** Opening statement of corpus uses, reformulation credited to Zhao et al. and Huidan et al., corpus list and training descriptions.
- **Intellectual relation:** Assigning word categories presupposes a decision about word boundaries. The visible syllable delimiter is operational input, not evidence that the syllable is the unit users want to query.
- **Grammatical realization:** The opening keeps annotated corpora in subject position long enough to name their practical uses, then adversative clauses give the input string and the tagger incompatible requirements. The first-person verb of reformulation marks an analytical solution, not failure of an earlier tagger. The corpus description uses a short, unqualified negative about balance, followed by the separate availability explanation.
- **Progression:** State uses → identify the external condition on tagging → show it is missing → introduce a measurable surrogate → state where the supervised examples came from.
- **Counterfactual:** “The workflow tokenizes Tibetan on syllable markers” would skip the central distinction between recognizing input units and constructing the output tokens.
- **Transfer limit:** Name both the expedient basis for sampling and any transfer limitation. Sparse input preparation for later use does not erase the labor of preparing supervised examples.

## 67–73 · Keep learned labels and deterministic conversions visible

- **Witness and attribution:** The two syllable inventories, known/unknown labels, conversion examples and transition to the POS tag-set decisions.
- **Intellectual relation:** A position label identifies a possible role; deterministic recombination must enact that role and can reject a split that cannot occur on a given form. Linguistic rules and the learned prediction do different work.
- **Grammatical realization:** The successive subjects are the input, the model output and the script that changes it. The common step endings are procedural rather than rhetorical formulas. Conditional clauses distinguish which pieces of a compound label may be retained; having the converter as agent does not make the disputed position model-independent. P. 70’s direction wording about the following syllable is not transparent; the illustrated plain form and detached ending at least make the intended result inspectable.
- **Progression:** Represent the available positions → give a sample of label output → work transformations on real examples → retain linguistic distinctions where useful for later lookup rather than making every distinction a label.
- **Counterfactual:** “The system cleans up segmentation” loses the input and output of this stage and makes it impossible to say which part is automatic correction, and which part remains a prediction.
- **Transfer limit:** Demonstrate input and output together before asking an editor to interpret a technically compact description of a transformation.

## 73–80 · Put aggregate results beside difficult cases and unequal baselines

- **Witness and attribution:** The two syllable inventory runs, Tables 6–7 with the personal-name error, POS results and the input limits recorded in notes 10–11.
- **Intellectual relation:** Known and unknown items do not contribute equally to overall performance. A falsely predicted ending can distort subsequent labels and the eventual tokenization. Separately evaluated POS on already divided words does not measure that cascade.
- **Grammatical realization:** In the initial evaluation prose explicit denominators identify what was held out. After Table 6 a condition turns the reported success into a statement about what happens if a label is wrong. The worked example tracks a changing object through consecutive clauses rather than labeling the full string simply erroneous. The unsupported magnitude in the prose around Table 6 should not be repeated: the displayed unknown-syllable difference is 0.2 percentage points.
- **Progression:** Define the metrics and subsets → present distributions → test a failure as a sequence rather than a rate → preserve separate conditions for the next score and the cited competitor.
- **Counterfactual:** “The workflow beats the CRF at 93%” supplies a comparison the authors explicitly withhold: the systems were not tested on the same output unit under the same conditions.
- **Transfer limit:** A fixed, inspectable error example can reveal dependency, not its frequency. Use the distributions for the latter.

## 80–89 · Recommend a scalable first pass, not an accomplished end-to-end result

- **Witness and attribution:** Joint closing and the settings and detailed outcome appendices.
- **Intellectual relation:** Modest input preparation and good component scores can justify attempting scale without proving full-workflow reliability. The [later ACTib study](meelen-roux-hill-2021-actib-prose.md) addresses an explicitly different evaluated output.
- **Grammatical realization:** Successive temporal and ordinal markers make the concluding workflow easy to replay. The final modal recommendation governs suitability, while the appendices unpack the otherwise compressed outcomes. The stronger prose about needing no prior knowledge applies to employing the prepared workflow, not to producing or validating its annotation rules.
- **Progression:** Restate the workflow → attach each reported score to a stage → justify application with scope limits → let the reader audit configuration and categories separately.
- **Counterfactual:** “The resulting corpus has 95% accurate tags” imports the POS-only benchmark into a corpus deployment not tested that way in this article.
- **Transfer limit:** Distinguish usability for applying a resource from expertise needed to build or audit it.

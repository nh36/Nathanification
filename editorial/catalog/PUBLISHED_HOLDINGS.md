# Published holdings reconciliation

The December 2026 `07 final published` folder contains 138 PDFs and two working ODTs, excluding three filesystem metadata files. There are 139 distinct file hashes; the two copies of the Cambridge historical phonology book are identical. The local, ignored `outputs/bibliography/final-holdings.tsv` compares **every file** against every register title and the pre-collation map hashes. An exact hash authenticates the bytes, not the role of the edition; a title hit is only a lead. Offprint covers sometimes name works other than the work inside.

## Changed readings

Thirteen of the fourteen provisional article maps were collated at their recorded anchors and repinned. The earlier PDFs remain in local holdings; the earlier hash, page cues and map can be recovered from commit `cd06f7b`. The comparison focused on the mapped arguments, displays and conclusions, not an exhaustive redline of every variant. The active maps and retrieval results now use the printed folios. No PDF, OCR or local path index was added to Git.

| Work | Earlier witness → published witness | Result at the loci checked |
|---|---|---|
| *Inventory of Tibetan Sound Laws* | Manuscript 1–24 → JRAS 441–457 | The numbered manuscript introduction becomes an unnumbered introduction; its distinction between rules and laws and the §16 exception docket survive. Same two moves, not a change in what the residue proves. |
| *Evolution of the Burmese Vowel System* | Second proof 64–79 → TPS 64–79 | Opening, ‘snake’ contrast, tables and inventory retain folios; normalized body alignment is unusually close. This is an edition upgrade, not evidence of revised reasoning. |
| *Tibetan -las, -nas and -bas* | Manuscript 1–41 → CLAO 3–38 | The sea-god opening moves from manuscript 28 to printed 27; the balanced conclusion and its qualification of comparative *-las* survive, now in numbered §6. |
| *Six Vowel Hypothesis* | Manuscript 1–51 → BCL 1–69 | The ‘bow’ reading is on p. 8; the contrasting groups of cognates and the scope of the conclusion survive. Table expansion and production layout make any constant page offset unsafe. |
| Burmish affricates | Typeset copy 334–345 → SOAS WPL 334–345 | The unnumbered opening and the §-level and table anchors match; an identical folio scheme was not taken as proof of identical bytes. |
| *Three Notes on Laufer’s Law* | Proof 1–15 → LTBA 57–72 | Final p. 69 n. 17 adds three studies that appeared during production and are explicitly presented as building on this paper. The chronology of research cannot be recovered from issue dates alone. The main-text four-way split and the residual trio survive. |
| Mongolian indirect speech | Marked proof 1–8 → CAJ 11–18 | The three embedding diagnostics and the unresolved classification survive. JSTOR labels volume 56 as 2012/2013; the profiles give 2014. Keep the volume and folios stable rather than date a methodological change from this discrepancy. |
| Chinese codas | Brill proof 1–19 → CLAO 91–109 | The series of conditioning changes and test comparing the two vowels survive, including the distinction between testing one subgrouping diagnostic and refuting the subgroup itself. |
| *sku bla* | Corrected proof 1–9 → Cahiers d’Extrême-Asie 49–58 | The annal-silence paragraph is on p. 55 and the spiritual-counterpart conclusion on p. 58. The scan's extraction can duplicate text from a facing page; use printed folios and rendered reading order. |
| Black-headed formula | Manuscript 1–16 → ZAS 203–216 | The printed argument retains the repeated contrasts and first-person evaluation at the apocalyptic inversion, then advances the possible dictionary entry. The 2013 chapter remains a related publication, not a surrogate for the 2016 journal witness. |
| Chinese final *-r* | Corrected proof 190–204 plus query → BCL 190–204 | The 2017 proof imprint and trailing production query do not belong to the published 2016 issue text. The scales of evidence and their anchor folios survive. |
| *Bailang* | Proof starting at 345 → BEFEO 386–429 | The apparatus, paired lists and note 20 are recoverable at the new folios. The repository cover must not be counted as part of the article. |
| Passive construction | Proof 9–24 → Bulletin of Tibetology 213–228 | The final roadmap still takes readers through perception and affected-party continuity before returning to the sea example. At proof p. 12 / final p. 216 the duplicated section locator is removed, counterexample compounds are consistently hyphenated, and spelling is regularized; the concession and scope restriction to manuscript A survive. These changes do not establish an authorial preference. |

**Still provisional:** the supplied honorifics PDF is identical to the March 2023 proof already mapped, with pages 1–5 rather than 479–483. Direct acquisition from the [publisher DOI](https://doi.org/10.30184/BCL.202212_15.0032), [SOAS file](https://soas-repository.worktribe.com/OutputFile/419493) and [author upload](https://www.academia.edu/105679587/The_e_grade_in_Tibetan_Honorifics) returned HTTP 403. The indexed record with p. 479 visible is not a complete downloadable witness. Collected scans of the 2005 letter paper and the 2005 ‘write’ paper had no usable front-page text; the existing pinned readings are the better working witnesses. The 2009 Tibetan initial and 2014 Dempsey files are byte-identical to the existing pins, with the same extraction limitations. The new final scans of *Inventory*, *Six Vowels* and *sku bla* warrant visual checking of forms, tables and paragraph breaks even when a text search finds the right page.

## Other holdings and attribution

- The Chinese character-formation graphs article is joint by its printed byline, and the 2019/2020 profile entries refer to the same DOI and pages. The tagged Tibetan corpus article is also joint, distinct from the similarly titled talk. The published *lan* offprint again confirms Zadoks’s byline. The *Share the sweets* offprint names Sonam Dugdak first and Hill second; it was incorrectly described as sole-authored in the prose concordance, not counted among the 51.
- The 2018 Tibetan pronoun text remains a translation. The Hahn translation should be cited by its issue colophon, not by the loose PDF filename. The 2025 Schuessler response remains a research reply. *Working with Dead Languages* names James Clackson and Hill; it is a chapter, not a sole-authored book or article. Source matching across other chapter, review and translation leads remains a manual verification queue.
- Keep other scholars' reviews of the Cambridge phonology book, the verb-stem lexicon, the inscription collection and the edited volumes separate from Hill's own reviews. Responses in the allofams exchange can provide disciplinary comparators; they do not establish Hill's choices or co-author contributions. The Chinese historical phonology files dated 2023, 2025 and 2026 are candidate translation-stage witnesses, not automatically separate authored books or versions of record. The two ODTs are working documents, not outgoing publications.

The four sets in circulation—availability, bibliographic identity, textual collation and depth of analysis—are distinct. For example, an authoritative scanned witness may be available while individual graphemes still need verification, and a freshly repinned map may still have no sentence-level assessment.

## Manual checks of weak title leads

The front matter is not always the title of the contribution. The following decisions used the chapter opening, a review byline, an explicit attribution, or the volume colophon rather than the guessed title match.

| Holding or lead | Disposition |
|---|---|
| ‘Shave’; *Pluralis majestatis*; survey of Trans-Himalayan scholarship | Confirmed sole-authored chapters (`tcd:267635`, `tcd:226851`, `tcd:233255`). The first required reading the scanned chapter title, not the empty font extraction. |
| ‘brtsan’ | The filename designates an example, not the title. The printed work on pre- and superscription in Tibetan orthography is `tcd:267636`; its 2022 colophon takes precedence over the filename. |
| Manson offprint | The joint *Gter ma of Negatives* chapter is `tcd:226852`; the editors' names and volume title are not its byline. |
| Hill/Fee anthology excerpt | The 2013 anthology credits the Hill and Fee translation in *The Harvard Advocate* (Winter 2008). Keep the anthology witness and the earlier translation distinct from a new original argument. |
| Tangut and Turin/Zeisler reviews | Each had two profile rows. The title and byline identify one *Archiv Orientální* review article and one *European Bulletin of Himalayan Research* review respectively; merged without merging the genres. |
| Other weak review matches | The Sommerschuh, van Schaik, Thangmi, Huber/Blackburn and Baxter/Sagart offprints match the subjects of the existing review records. The scanned critique of the 2010 verb-stem lexicon is review context, not a Hill-authored review. |
| Li and Hill Tujia | The local Tujia filename identifies the example language in *Printed Text Recognition for Lexical Lists in Chinese–IPA Glossing*, not a further joint publication. Match `tcd:259545` to DOI `10.5334/johd.119`. |
| *Working with Dead Languages* | Joint chapter by James Clackson and Nathan W. Hill, Wiley (2026), DOI `10.1002/9781119898023.wbcdl061`; registered without an institutional profile match. The publisher PDF in the final folder replaces the earlier V2 proof at the checked anchors. |
| Chinese versions of the Cambridge book | The title pages show the author's name separately from translator credits. The 2023 file names one translator; the 2025 and 2026 files list three. The preliminary pages checked do not carry a publishing colophon or ISBN. These are distinct local stages, not evidence of three separately published books. |

This resolves several low-scoring matches but is not certification of every holding. The remaining source-level queue includes scans where the title or byline has not been read from a legible page, further chapter and review cluster checks, and determining final publication status for the Chinese translation stages.

# Publication inventory and coverage

Start with [coverage.tsv](coverage.tsv), which has one row per reconciled work or unresolved lead. It records authorship, genre, institutional records, the identified published edition, access and extraction status, and the location of any candidate map. The original catalogue leads are preserved in [institutional-records.tsv](institutional-records.tsv). [Reconciliations](reconciliations.yaml) give the evidence for manual decisions. [editions.tsv](editions.tsv) records selected relationships between versions, including preprints, repository copies and versions of record. Add new edition witnesses to the existing work where possible. Record the canonical citation in the work row and bind a map to the specific witness actually read.

## Current coverage

The two institutional lists supply 267 records. Reconciliation now yields 171 work rows, including 52 sole-authored article leads, 28 co-authored article leads, and five article leads with unresolved attribution. The sole-authored queue fell from 60 to 52 by reconciling duplicate leads, not by discarding eight distinct articles. Forty of its 52 identities are verified, up from 27 after the second batch. Catalogue omissions and unresolved duplicates can still change the denominator.

Twenty-nine sole-authored articles, one separately classified sole-authored reply, and one co-authored article have candidate maps; 23 sole-authored article leads are still pending, including 11 with verified identities. The [third reading batch](../PUBLICATION_READINGS_III.md) adds 13 articles and notes, two read against proofs. Candidate status records analyst reading and awaits substantive review. Across the register, 32 work rows have usable witnesses, three need extraction repair, one has an unresolved reading edition, one has unverified publication status, and 134 remain unassessed.

The [local probe](local-probe.tsv) is a separate check: 46 of the 52 sole-authored article leads produced possible witnesses, five yielded no hit, and one title was too short to match safely. The scanner checked the first three pages of 1,148 PDFs, encountered two extraction errors, and returned 208 work–file hits. Journal searches recovered three of the five no-hit items (Hare, first-person singular pronouns and zero nominalization). A hit need not be the right document: the *sku bla* article cites *Envoys of Phywa to Dmu*, while the Digital Himalaya issue PDF actually contains *Envoys* and is available for the next reading. A probe can also miss an article inside a whole issue: the article on *‘bri* ‘to write’ starts on p. 177 of issue 69, despite both profiles citing issue 68.

The author-facing [Academia publication list](https://tcd.academia.edu/NathanWHill) and individual entries supplied additional checks for the [Wylie note](https://www.academia.edu/2529072/A_note_on_the_history_and_future_of_the_Wylie_system), [Burmish merger](https://www.academia.edu/4958469/The_merger_of_Proto_Burmish_ts_and_%C4%8D_in_Burmese), [*sku bla*](https://www.academia.edu/87878664/The_sku_bla_Rite_in_Imperial_Tibetan_Religion), [part-of-speech study](https://www.academia.edu/25806809/Tibetan_part_of_speech_conundrums_ma%E1%B9%85_and_yun_ri%E1%B9%85), and [2016 mythic-formula article](https://www.academia.edu/30767062/Come_as_lord_of_the_black_headed_an_Old_Tibetan_mythic_formula). These are selective checks, not a concordance against a complete author-maintained bibliography. Authenticate the item against the journal or repository before treating a public upload as the published witness.

For the remaining sole-authored articles, start with verified publication identities and available witnesses. Keep the 2007 aspiration paper outside the retrieval index for further evaluation. Check the edition and extraction quality for each local candidate before reading. For leads without a candidate, check publisher and repository records, then record the result of the access search. Extend coverage by reconciling the author's bibliography with both profiles and checking the categories the profiles represent poorly, particularly replies, proceedings and recent publications. For books, bind chapter analyses to the chosen edition and add an overarching map after the chapter readings. For joint publications, record any documented attribution and assign observations to the published work when attribution is uncertain.

## Reproduction

The input pages were saved on 6 December 2026. Fetch fresh copies to update the inventory. Use the same snapshots to reproduce the present tables. [Trinity College Dublin profile](https://www.tcd.ie/slscs/staff/hillna/) · [SOAS profile](https://www.soas.ac.uk/about/nathan-w-hill)

| Snapshot | SHA-256 |
| --- | --- |
| `outputs/bibliography/tcd.html` | `7e7ba2454e9f2b327f901bdb4156d0d36821be0d7bacfde7c0d47c31da53051c` |
| `outputs/bibliography/soas.html` | `a9a6d0469b0665d8bbd7bcd7f5e886a1a456952511349156348a190664f32117` |

From the repository root with the project dependencies installed and `pdftotext` available, run:

```sh
python scripts/build_publication_register.py outputs/bibliography/tcd.html outputs/bibliography/soas.html
python scripts/probe_local_editions.py corpus editorial/catalog/coverage.tsv editorial/catalog/local-probe.tsv outputs/bibliography/local-candidates.tsv
```

The builder merges unique cross-profile title pairs when genre, year and apparent authorship agree. It applies the manually sourced corrections separately. Editorial appointments are outside the publication inventory. Before regenerating from changed snapshots, review changed record IDs and retain any needed superseded work IDs in the reconciliation file. Keep the input snapshots, path-level holdings list, extracted text and publication files in ignored storage. The tracked register contains bibliographic facts, aggregate holdings checks and analysis. Earlier aggregate stylistic statistics are documented as historical experiments in the [corpus audit](../AUDIT.md).

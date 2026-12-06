# Publication inventory and coverage

Start with [coverage.tsv](coverage.tsv), which has one row per reconciled work or unresolved lead. It records authorship, genre, institutional records, the identified published edition, access and extraction status, and the location of any candidate map. The original catalogue leads are preserved in [institutional-records.tsv](institutional-records.tsv). [Reconciliations](reconciliations.yaml) give the evidence for manual decisions. [editions.tsv](editions.tsv) records selected relationships between versions, including preprints, repository copies and versions of record. Add new edition witnesses to the existing work where possible. Record the canonical citation in the work row and bind a map to the specific witness actually read.

## Current coverage

The two institutional lists supply 267 records, reconciled to 159 work rows. The register contains **51 verified sole-authored research articles, all mapped**, plus 28 co-authored article leads. The denominator fell from 52 because the 2018 Tibetan pronoun study is a translation of the 2010 article. Seven review pairs, four translation pairs and one joint article pair were also reconciled without affecting the sole-authored count. See the [author-bibliography concordance](BIBLIOGRAPHY_CHECK.md) for scope decisions and discovery limits.

Of the 51 article maps, 37 use published witnesses (including scans and imperfect extracts), nine use proofs, four use manuscripts and one uses a local typeset witness whose match to the published file has not been established. No eligible registered article is unread. The proof and manuscript locators are not journal folios. The catalog records edition-access obstacles and [the synthesis](../PUBLICATION_READINGS_IV.md) explains what that means for interpretation and reuse. A separately classified reply and a co-authored article also have maps. All maps are candidate analyst readings, not author endorsements.

The [local probe](local-probe.tsv) is a separate check: 46 of 51 titles produced possible witnesses, four yielded no hits, and one was too short for safe matching. The scanner checked the first three pages of 1,148 PDFs, encountered two extraction errors, and returned 208 work–file hits. Journal searches recovered misses. A hit can be a citation rather than the work itself, as with *sku bla* citing *Envoys of Phywa to Dmu*. The probe can miss a paper inside a whole issue, as it did for *‘bri* ‘to write’ (p. 177 of issue 69, not 68).

The author-facing [Academia publication list](https://tcd.academia.edu/NathanWHill) and individual entries supplied additional checks for the [Wylie note](https://www.academia.edu/2529072/A_note_on_the_history_and_future_of_the_Wylie_system), [Burmish merger](https://www.academia.edu/4958469/The_merger_of_Proto_Burmish_ts_and_%C4%8D_in_Burmese), [*sku bla*](https://www.academia.edu/87878664/The_sku_bla_Rite_in_Imperial_Tibetan_Religion), [part-of-speech study](https://www.academia.edu/25806809/Tibetan_part_of_speech_conundrums_ma%E1%B9%85_and_yun_ri%E1%B9%85), and [2016 mythic-formula article](https://www.academia.edu/30767062/Come_as_lord_of_the_black_headed_an_Old_Tibetan_mythic_formula). These are selective checks, not a concordance against a complete author-maintained bibliography. Authenticate the item against the journal or repository before treating a public upload as the published witness.

Keep the 2007 aspiration paper mapped but outside the retrieval index for further evaluation. Repin a provisional map only after comparing the published witness and rechecking its anchors. For books, bind chapter analyses to the chosen edition and add an overarching map after the chapter readings. For joint publications, record any documented attribution and assign observations to the published work when attribution is uncertain.

## Reproduction

The input pages were saved on 6 December 2026. Fetch fresh copies to update the inventory. Use the same snapshots to reproduce the present tables. [Trinity College Dublin profile](https://www.tcd.ie/slscs/staff/hillna/) · [SOAS profile](https://www.soas.ac.uk/about/nathan-w-hill)

| Snapshot | SHA-256 |
| --- | --- |
| `outputs/bibliography/tcd.html` | `7e7ba2454e9f2b327f901bdb4156d0d36821be0d7bacfde7c0d47c31da53051c` |
| `outputs/bibliography/soas.html` | `a9a6d0469b0665d8bbd7bcd7f5e886a1a456952511349156348a190664f32117` |
| `outputs/bibliography/orcid-works.json` | `7fe425a7a98d998a846840ae845cfb34246e98ab51e2c6ff008d75ea21a9d71d` |
| `outputs/bibliography/openalex-works.json` | `222eac98d220adb9ed260c7abe845f370f4122bf284316f9282fffdd5b428d15` |

From the repository root with the project dependencies installed and `pdftotext` available, run:

```sh
python scripts/build_publication_register.py outputs/bibliography/tcd.html outputs/bibliography/soas.html
python scripts/probe_local_editions.py corpus editorial/catalog/coverage.tsv editorial/catalog/local-probe.tsv outputs/bibliography/local-candidates.tsv
```

The builder merges unique cross-profile title pairs when genre, year and apparent authorship agree. It applies the manually sourced corrections separately. Editorial appointments are outside the publication inventory. Before regenerating from changed snapshots, review changed record IDs and retain any needed superseded work IDs in the reconciliation file. Keep the input snapshots, path-level holdings list, extracted text and publication files in ignored storage. The tracked register contains bibliographic facts, aggregate holdings checks and analysis. Earlier aggregate stylistic statistics are documented as historical experiments in the [corpus audit](../AUDIT.md).

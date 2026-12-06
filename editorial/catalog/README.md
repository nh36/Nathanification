# Publication inventory and coverage

Start with [coverage.tsv](coverage.tsv), which has one row per reconciled work or unresolved lead. It records authorship, genre, institutional records, the identified published edition, access and extraction status, and the location of any candidate map. The original catalogue leads are preserved in [institutional-records.tsv](institutional-records.tsv). [Reconciliations](reconciliations.yaml) give the evidence for manual decisions. [editions.tsv](editions.tsv) records selected relationships between versions, including preprints, repository copies and versions of record. Add new edition witnesses to the existing work where possible. Record the canonical citation in the work row and bind a map to the specific witness actually read.

## Current coverage

The two institutional lists supply 267 records. Reconciliation yields 180 work rows, of which 24 have verified identity, 64 join matching institutional leads and 92 have a single institutional lead. The article queue contains 60 sole-authored leads, 28 co-authored leads and five with unresolved attribution. The remaining rows include 34 chapters, 21 reviews, eight edited volumes, eight translations, five conference papers, five review articles, three books, one preprint, one reply and one working paper. These counts describe the current register. Catalogue omissions and unresolved duplicates can change the denominator.

Nine sole-authored articles, one sole-authored reply and one co-authored article have candidate maps. The reply uses an advance witness. Candidate status records completed analyst reading and awaits substantive review. Eleven work rows have usable text, counting the advance witness, three need extraction repair, one has unverified publication status and 165 remain unassessed. [local-probe.tsv](local-probe.tsv) gives a separate, preliminary holdings check. Of the 60 sole-article leads, 50 produced possible local witnesses, nine yielded no hit and one title was too short to match safely. The scanner checked the first three pages of 1,148 PDFs, encountered two extraction errors and returned 229 file hits. A title in a reference list, an old typeset copy or a duplicate can yield a hit. Diacritics, OCR errors and title variants can conceal a copy. Both kinds of result require checking against the issue and the local witness.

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

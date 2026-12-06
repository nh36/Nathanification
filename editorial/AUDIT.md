# Corpus, profiles and software audit

Audit date 6 December 2026. The baseline was repository commit `3c0b803` and the local corpus and derived files available alongside it. The numerical results below refer to those snapshots.

## Which corpus produced which results?

| Artifact | Provenance and result | Suitable use |
|---|---|---|
| `data/processed/metadata.json` | Legacy file-level harvest. 537 files, 3,835,745 words, 222,554 sentences and 77,910 paragraphs. | Inventory of that extraction run. |
| `global_profile.json` | Legacy processed streams. 537 documents, 3,684,788 words, 212,465 sentences, 75,314 paragraphs and a mean sentence length of 17.343. Its profile denominators differ from the raw extraction totals. | Historical baseline with contaminated inputs. |
| `genre_profiles.json`, `genre_differences.json`, `chronological_profiles.json`, `diachronic_analysis.json`, `diachronic_report.md`, `stable_features.json`, `variable_features.json` | Legacy processed streams. The saved stable-features object is empty. | History of experiments. Genre and time effects need recalibration on verified editions. |
| `transliteration_report.json` | Legacy `processed/texts.jsonl`. Its 1,071 flags include heuristic matches. | Examples for rule inspection. |
| `data/curated/curation_report.json` and `documents.jsonl` | The report includes 82 English publication records, one with no suitable file and zero words. The saved stream has **81 rows and 608,311 recorded words**. The stream labels 54 articles, 11 reviews, 10 chapters, 5 books and 1 dissertation. | Candidate English inventory. Publication and source type still need checking. |
| `documents_chinese.jsonl`, `documents_french.jsonl`, `all_documents.jsonl` | The first two add 31 and 4 rows respectively, all lacking a source path. The combined stream includes the 81 English rows and the 31 Chinese-labelled rows. It excludes the French stream and totals **112 rows and 875,227 recorded words**. | Identify records for source verification. Treat language and genre as provisional. |
| `corpus_unified.jsonl` and `audience_profiles.json` | The unified stream preserves the combined stream's ordered IDs and exact texts. It changes 31 language labels to English and labels 77 rows comparative and 35 Tibetan specialist. The audience profiles match those counts and the respective word totals of 601,200 and 274,027. The profile producer was not recovered. | The splits describe the supplied labels. The rate differences have no matched comparison here. |
| `rich_stylometrics.json` | Exact replay from either 112-row curated stream. **801,664 regex tokens**, with a mean of document-level sentence averages of **28.0086**. The script's current default is the 81-row English stream, which gives 577,242 regex tokens and 28.1046. | Reproduce an extraction-dependent statistic with a named input and tokenization. |
| `transliteration_guide.json` | The 112-row combined stream reproduces the saved structured counts and frequencies. The replay's only differing field is `/tibetan/notes`, with strings that render a dictionary and sample items from sets. | Inspect candidate forms with edition and context. The inferred audience and period labels and incidental lexical matches need review. |

The legacy record `2016 ar Song refutation/Song 2014 Stop codas in OC.pdf` alone supplies 15,811 recorded words by another author. Curated records still need an edition check. For example, an English-language paper on the Tibetan letter often called *a-chung* carries a Chinese label, the dissertation record selects a file under `Prospectus/`, and an encyclopedia entry selected from `2004 Holy People entries` is labelled an article. An exact-text comparison can find identical extraction rows. Two versions of one publication can differ by text and still count twice. The March comprehensive review combines figures with different denominators. Use the table above to identify the relevant snapshot. [March review](../style_profile/COMPREHENSIVE_REVIEW.md)

## Software and reproducibility

| Area | Baseline implementation | Implication |
|---|---|---|
| Ingestion and curation | Local extraction and selection modules, corpus profiling and a CLI ingest command. `ingest` writes `documents.jsonl` and `texts.jsonl` using `id`; the legacy analytical streams use `doc_id` and also require sentence and paragraph files. | Running the default ingest against existing processed data can overwrite incompatible artifacts. The steps for rebuilding all saved profiles are incomplete. |
| Diagnostics | Rules for scripts, some terminology and prose patterns, passive constructions, clichés, weak openings, nominalizations and rhetorical negation, with Markdown, JSON and annotated reporting. | The rules flag inspectable candidates. Several configured preferences have no path through the rule engine. |
| Transliteration | Tibetan Wylie/phonemic conversion and script and transliteration checks. The converter emits warnings for unsupported Sanskrit and Chinese conversions. | Validate scripts and forms against the edition and venue. The corpus guide contains ordinary words such as “can”, “press” and “being” among apparent language matches. |
| Revision | The original brief envisages deterministic checks followed by model-assisted minimal editing, author and contrast profiles, terminology control and comparative evaluation. The original prompt and heuristic scaffolds do not supply a working reviser or benchmark. | The new workflow enables an edition-bound close reading and candidate revisions for review. It can be used without the numerical profiles. |

The baseline had eight tests, all covering rhetorical negation. The raw corpus, processed and curated inputs and working outputs are ignored. The unanchored `corpus/` ignore rule also covers local `src/corpus/` modules, which are missing from the tracked baseline. Dependencies specify version floors, and extraction depends on local tools and source selection. A clean checkout can inspect the published map records and run the editorial commands. Full corpus re-creation still requires the source archive, a trackable extraction and selection pipeline, environment versions, and a publication manifest. [Original development brief](../README_nathanification_machine.md)

Run the audit from the checkout with the local snapshots present.

```sh
python -m src.cli corpus-audit > outputs/corpus-audit.json
python -m src.cli corpus-audit --replay > outputs/corpus-audit-replay.json
```

The report fingerprints inputs and saved profiles, compares curated row IDs and texts, counts missing source paths and optionally reruns the two curated analyzers in memory. It reports absent snapshots as unavailable. When building an editorial reference set, record the DOI, publication year, venue, author order, article form, intended audience, source file and its hash. Check that the selected file is the publication represented by the record and that its main text, notes, tables and bibliography can be recovered with known boundaries. Use that verified subset for arguments about authorial practice.

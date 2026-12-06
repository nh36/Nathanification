# Nathanification Machine

A development brief for building a prose-style analysis and revision system that helps restore and preserve Nathan Hill’s scholarly prose style in drafts that may have been partly or heavily produced with AI assistance.

## Current editorial workflow

The argument maps, corpus audit, and manuscript pilot are documented in the [research article editorial workflow](editorial/README.md). The development brief follows.

## 1. Purpose

The aim of this project is not merely to make prose “better” in a generic sense. It is to make prose more recognizably Nathanian.

The software should help with three related tasks:

1. detect departures from Nathan’s established scholarly style
2. suggest revisions that move a draft back toward that style
3. preserve scholarly conventions specific to Nathan’s work, especially in historical linguistics, philology, and Asian studies

The system should be designed as a two-stage pipeline:

1. **Deterministic layer**
   - explicit rules
   - pattern matching
   - style diagnostics
   - transliteration and script checks
   - lexicon and terminology checks
   - syntactic tests
   - warnings and hard failures where appropriate

2. **Heuristic layer**
   - LLM-assisted analysis and revision
   - style-sensitive prompting
   - ranked suggestions rather than blind rewriting
   - ability to explain why a passage does or does not sound like Nathan

The underlying idea is to combine old-fashioned language-modeling in the philological sense with modern LLM-based editing.

## 2. Core design principle

The agent should treat “Nathan’s style” as a structured object with several layers, not as a vague aesthetic impression.

At minimum, model the following levels separately:

- **Scholarly conventions**
- **Orthography, scripts, and transliteration**
- **Lexicon and preferred terminology**
- **Syntax**
- **Rhetorical habits**
- **Register and tone**
- **Argumentative structure**
- **Authorial idiosyncrasies across time**

The system should not collapse these into one score too early. It is better to diagnose which layer is drifting than simply to say that a passage is or is not in style.

## 3. Inputs assumed to exist in the repository

The repository can initially be assumed to contain only:

- `README.md` (this file)
- one separate file containing Nathan’s complete published output

The coding agent should therefore begin by designing the rest of the repository structure.

Because the published-output file may be large, messy, and heterogeneous, the first task is corpus preparation.

## 4. First milestone: corpus ingestion and normalization

The first engineering goal is to turn Nathan’s published output into a structured style corpus.

### 4.1 Tasks

Build an ingestion pipeline that can:

- read the source file safely
- split it into documents
- preserve document metadata where recoverable
- identify language/script segments
- normalize encoding
- preserve original-script material
- detect quotations and bibliography sections
- separate body prose from notes, references, tables, captions, examples, and appendices

### 4.2 Why this matters

Nathan’s prose style should be modeled primarily from prose he actually authored, not from:

- quoted passages
- bibliographies
- editorial boilerplate
- OCR noise
- transliterated data lists
- long extracts in other scholars’ styles

The corpus must therefore be segmented before stylistic analysis begins.

### 4.3 Deliverables

Create a `data/processed/` pipeline that outputs at least:

- `documents.jsonl`
- `paragraphs.jsonl`
- `sentences.jsonl`
- `tokens.jsonl`
- `metadata.json`

Each record should ideally preserve:

- document id
- publication year
- genre or document type if inferable
- section type
- paragraph id
- sentence id
- script distribution
- language guesses
- whether the sentence is likely quotation, note, bibliography, or body prose

## 5. Second milestone: build a style profile

The coding agent should construct a multi-layer style profile from Nathan’s corpus.

This should include both descriptive statistics and explicit preferences.

### 5.1 Descriptive profile

Measure at least the following:

- sentence length distribution
- clause density
- passive frequency
- active transitive clause frequency
- preferred connective inventory
- punctuation habits
- parenthesis frequency
- semicolon frequency
- colon frequency
- quotation-mark usage
- lexical richness
- type-token measures
- frequency of first-person singular and plural
- citation-integration patterns
- frequency of original-script insertions
- density of foreign-language terms
- frequency of German technical vocabulary
- rhetorical-question frequency
- hedging markers
- intensifiers
- evaluative adjectives
- common discourse moves in openings and conclusions

### 5.2 Preference profile

In addition to descriptive measurement, the agent should infer likely stylistic preferences, for example:

- preference for active over passive voice
- preference for direct, content-bearing formulations over vague academic padding
- preference for strong but controlled evaluative language
- preference for traditional historical-linguistic terminology
- preference for original script where relevant
- preference for explicit argument over generic scene-setting
- dislike of inflated contemporary academic jargon
- tolerance for elegance and allusion so long as the prose remains precise

These inferred preferences must always be stored as hypotheses with evidence, not as dogma.

## 6. Third milestone: diachronic style modeling

Nathan’s style has changed over time. The software must not assume a single timeless idiolect.

### 6.1 Requirements

Partition the corpus chronologically and compare:

- early publications
- middle period publications
- recent publications

Also compare by genre if possible:

- journal articles
- book chapters
- reviews
- grant-like prose
- emails or administrative prose, if ever added later
- introductions, conclusions, and book reviews, which may differ sharply in register

### 6.2 Goal

The agent should be able to answer questions such as:

- Which stylistic habits are stable across the whole career?
- Which are recent developments?
- Which conventions vary by genre rather than by time?
- Which transliteration or script practices changed and therefore should not be enforced blindly?

### 6.3 Output

Produce a `style_profile/` directory with both machine-readable and human-readable outputs:

- `global_profile.json`
- `chronological_profiles.json`
- `genre_profiles.json`
- `stable_features.json`
- `variable_features.json`
- `candidate_rules_for_review.md`

## 7. Fourth milestone: deterministic rule engine

Build a rule engine that performs explicit checks before any LLM rewriting is attempted.

This layer should be auditable, reproducible, and conservative.

### 7.1 Rule categories

#### A. Scholarly convention checks
Examples:

- original script expected but missing
- transliteration inconsistent within a document
- citation style inconsistent
- italics used inconsistently for foreign terms
- glossary or example conventions drift from house practice

#### B. Orthography and script checks
Examples:

- Tibetan transliteration inconsistent with preferred scheme
- Burmese transliteration inconsistent with preferred scheme
- Middle Chinese notation inconsistent with preferred scheme
- Greek, Chinese, Tibetan, Burmese, Sanskrit, or other scripts corrupted by normalization
- precomposed characters replaced by unstable combining sequences where avoidable

#### C. Lexicon and terminology checks
Examples:

- modern academic clichés
- vague filler phrases
- terminology Nathan avoids
- terminology Nathan prefers
- German technical terms that should remain in German
- historical-linguistic terms used loosely

#### D. Syntax checks
Examples:

- passive constructions
- excessive nominalization
- weak expletive openings
- buried agents
- overlong sentence chains
- awkward left-branching or right-branching
- repeated sentence templates suggestive of AI prose

#### E. Rhetorical checks
Examples:

- generic opening sentences
- empty transitions
- imprecise evaluative claims
- overuse of balance formulas such as “on the one hand / on the other hand”
- conclusions that merely summarize without sharpening the claim

### 7.2 Rule output format

Each flagged item should return:

- severity
- category
- exact text span
- explanation
- suggested action
- confidence
- whether the rule is global, time-specific, or genre-specific

### 7.3 Important constraint

The deterministic layer should almost never silently rewrite text. It should diagnose and optionally propose a transformation, but preserve full traceability.

## 8. Fifth milestone: heuristic / LLM layer

After deterministic analysis, run an LLM-based stylistic review.

This layer should not behave like a generic copyeditor. It should behave like a research assistant trained to imitate Nathan’s scholarly habits cautiously and transparently.

### 8.1 Core functions

The heuristic layer should:

- review flagged passages
- rank likely stylistic problems
- propose revisions
- explain the rationale for each revision
- distinguish between hard convention problems and softer stylistic concerns
- identify passages that sound generically AI-written
- identify passages that sound unlike Nathan even if grammatically correct

### 8.2 Prompting strategy

The prompt design should instruct the LLM to evaluate a passage at several separate levels:

1. scholarly conventions
2. transliteration and script conventions
3. lexical fit
4. syntactic fit
5. rhetorical fit
6. diachronic fit
7. genre fit

For each passage, require the model to produce:

- a diagnosis
- a minimally revised version
- a more assertively Nathanified version
- a note explaining what changed

### 8.3 Safety and control

The heuristic layer must not:

- hallucinate citations
- alter factual content
- alter foreign-language data
- normalize away script distinctions
- introduce ornamental prose without justification
- overwrite the author’s intended argument

It may suggest, but not silently impose, more literary or allusive phrasing.

## 9. Sixth milestone: build a Nathan-style feature inventory

The coding agent should generate an explicit inventory of features characteristic of Nathan’s style.

This inventory should be partly learned from the corpus and partly editable by hand.

### 9.1 Categories to include

- preferred and dispreferred words
- preferred and dispreferred phrases
- preferred connectives
- common sentence openings
- common sentence closings
- characteristic evaluative patterns
- preferred verbs
- passive triggers
- nominalization triggers
- cliché phrases
- generic AI phrases
- markers of weak academic prose
- markers of strong Nathan-like prose
- preferred ways of introducing examples
- preferred ways of framing disagreement
- preferred ways of making methodological claims
- preferred ways of dismissing bad arguments without sounding shrill

### 9.2 Data structure

Store these in a format like:

- `config/preferences.yaml`
- `config/dispreferred.yaml`
- `config/transliteration_rules.yaml`
- `config/script_policies.yaml`
- `config/rhetorical_patterns.yaml`

The project should be designed so Nathan can edit these files directly without retraining the entire system.

## 10. Seventh milestone: train old-style “language models”

In addition to using LLMs, build corpus-based local models in the older philological sense.

These do not need to be large neural systems at first.

### 10.1 Useful baseline models

Start with:

- word frequency lists
- n-gram models
- collocation analysis
- keyness analysis against a general academic corpus
- sentence-template clustering
- syntactic pattern frequency
- passive-construction frequency models
- embedding-based nearest-neighbor search for stylistic analogues

### 10.2 Why these matter

These models provide interpretable evidence and help avoid mystical “style” judgments.

For example, the system should be able to say:

- this connective is rare in Nathan’s writing
- this noun phrase pattern is common in generic academic prose but rare in Nathan
- this sentence resembles examples from Nathan’s reviews but not from his research articles
- this passage is lexically closer to general LLM output than to Nathan’s corpus

## 11. Eighth milestone: benchmarking against negative corpora

To detect style drift, the system should compare Nathan’s prose not only to itself, but also to contrastive corpora.

### 11.1 Contrastive corpora to consider

- generic contemporary academic prose
- AI-generated academic prose
- journal boilerplate
- student essay prose
- Nathan’s own administrative writing, if later available
- prose from nearby scholars, if legally and practically feasible

### 11.2 Goal

A style-checking system improves if it can identify not only what Nathan does, but what he distinctly does not do.

This is especially important for detecting:

- generic AI cadence
- bureaucratic academic jargon
- fashionable but empty terminology
- sentence rhythms that are grammatical but unlike Nathan

## 12. Ninth milestone: build the review workflow

The end-user workflow should be simple.

### 12.1 Proposed pipeline

1. user supplies draft
2. system ingests draft
3. deterministic engine flags issues
4. style scorer estimates degree of Nathan-likeness by layer
5. heuristic layer reviews flagged spans
6. system generates:
   - annotated report
   - revised draft
   - changelog
   - uncertainty notes

### 12.2 Outputs

At minimum produce:

- `report.md`
- `report.json`
- `revised_minimal.md`
- `revised_aggressive.md`
- `diff.html` or equivalent
- `uncertainties.md`

### 12.3 Modes

Implement at least three modes:

- **Audit mode**: diagnose only
- **Suggest mode**: provide edits but do not apply
- **Revise mode**: apply selected edits with full changelog

## 13. Tenth milestone: interpretability and evidence

This project will only be useful if it explains itself.

Every nontrivial stylistic recommendation should ideally cite one or more of:

- a hard-coded preference rule
- corpus statistics
- parallel passages from Nathan’s own writing
- genre-based evidence
- diachronic evidence

The user should be able to inspect why a change was suggested.

## 14. Suggested repository structure

```text
.
├── README.md
├── data/
│   ├── raw/
│   ├── processed/
│   └── contrastive/
├── config/
│   ├── preferences.yaml
│   ├── dispreferred.yaml
│   ├── transliteration_rules.yaml
│   ├── script_policies.yaml
│   └── rhetorical_patterns.yaml
├── notebooks/
├── src/
│   ├── ingest/
│   ├── corpus/
│   ├── rules/
│   ├── heuristics/
│   ├── scoring/
│   ├── prompts/
│   ├── reports/
│   └── utils/
├── tests/
├── outputs/
└── style_profile/
```

## 15. Suggested implementation order

The coding agent should not start with prompt engineering. It should start with corpus preparation and measurable diagnostics.

Recommended order:

1. repository scaffolding
2. corpus ingestion and segmentation
3. script and transliteration detection
4. basic corpus statistics
5. feature inventory extraction
6. deterministic rule engine
7. contrastive corpus support
8. Nathan-likeness scoring
9. heuristic LLM prompts
10. end-user CLI or notebook workflow

## 16. Suggested first sprint

A practical first sprint should aim for something usable quickly.

### Sprint 1 target

Build a command-line tool that can:

- load Nathan’s corpus
- ingest a draft
- detect script usage
- flag passive voice
- flag common academic clichés
- flag generic AI-style phrases
- flag transliteration inconsistencies from editable rule files
- generate a markdown report
- produce a lightly revised version using templated or LLM-assisted suggestions

### Sprint 1 success criterion

The tool should be good enough to run on one article draft and produce a report that Nathan finds recognizably useful, even if incomplete.

## 17. Research questions for the agent to investigate while building

The coding agent should explicitly investigate the following questions and record answers in development notes:

1. Which features of Nathan’s style are stable enough to become hard rules?
2. Which features vary too much to be rules and should remain heuristics?
3. Which features are genre-sensitive?
4. Which features changed over time?
5. Which style markers can be detected deterministically?
6. Which require LLM judgment?
7. Which transliteration and script conventions can be normalized automatically without risk?
8. Which should only ever be flagged for human review?
9. How much of “Nathan’s style” is lexical, and how much is syntactic or rhetorical?
10. Can AI-generated prose be detected reliably by comparison against Nathan’s own sentence rhythms and discourse patterns?

## 18. Non-goals

The system should not try to become:

- a generic grammar checker
- a citation manager
- a full philological parser for all Asian languages
- a fully autonomous rewriter
- a black-box style-transfer system that conceals what it changed

The point is controlled restoration of authorial style, not magical transformation.

## 19. Risks and pitfalls

### 19.1 Overfitting
The system may imitate surface quirks while missing deeper argumentative habits.

### 19.2 Diachronic confusion
Older transliteration practices may be mistaken for current preferences.

### 19.3 Genre confusion
Review prose, grant prose, and research prose may differ significantly.

### 19.4 False confidence
LLMs may produce elegant but inauthentic “Nathan-sounding” sentences.

### 19.5 Corrupted scholarly content
Aggressive rewriting may damage examples, data, or technical claims.

### 19.6 Misidentifying quotations
Quoted passages may pollute the style model if not filtered out.

## 20. Evaluation plan

Do not evaluate only by vibes.

Use at least four kinds of evaluation:

1. **Face-validity evaluation**
   - Does Nathan find the flags and edits sensible?

2. **Feature-level evaluation**
   - Are passive constructions detected accurately?
   - Are script inconsistencies detected accurately?
   - Are cliché phrases detected accurately?

3. **Ablation evaluation**
   - What improves when deterministic rules are added?
   - What improves when contrastive corpora are added?
   - What improves when diachronic profiles are added?

4. **Blind comparison**
   - Present Nathan with original vs revised versions without labels.
   - Ask which sounds more like his own finished prose.

## 21. Immediate tasks for the coding agent

The first actions the agent should take are:

1. create the repository scaffold described above
2. inspect the published-output file and document its format
3. write an ingestion script
4. write a document/paragraph/sentence segmenter
5. write script-detection utilities
6. produce a first corpus report
7. draft an initial editable preference file with placeholders
8. implement a small first set of deterministic rules
9. run the tool on a short sample draft
10. write development notes recording what worked, what failed, and what needs manual specification from Nathan later

## 22. Final conceptual point

This project should aim for a collaboration between human judgment, corpus evidence, and LLM assistance.

The ideal output is not a machine that impersonates Nathan automatically. It is a machine that helps Nathan notice when a draft has drifted away from his own habits, conventions, and rhetorical instincts, and then helps him bring it back under deliberate authorial control.

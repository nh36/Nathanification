# Nathanification Machine - Comprehensive Review Report

For the December 2026 provenance check and replay results, see the [corpus, profiles and software audit](../editorial/AUDIT.md). The figures below document the March review.

## Executive Summary

After thorough review and refinement, here are the key findings from the corpus analysis:

### Corpus Statistics (Properly Curated)

| Metric | Value |
|--------|-------|
| **Total Publications** | 112 documents |
| **Total Words** | 801,664 |
| **Date Range** | 2004-2025 |
| **Genres** | Articles (55), Reviews (11), Chapters (10), Books (5), Dissertation (1) |

### Comparison: Before vs After Curation

| Aspect | Before | After | Notes |
|--------|--------|-------|-------|
| Document count | 537 | 112 | Removed duplicates, drafts, other authors |
| Word count | ~3.8M | 801K | Cleaner, deduplicated corpus |
| Quality | Mixed (OCR errors, duplicates) | Best version per publication | Word/text preferred over OCR'd PDF |

---

## 1. Rich Stylometric Analysis

### Lexical Features
- **Type-Token Ratio**: 0.294 (moderate vocabulary diversity per document)
- **Average Word Length**: 4.80 characters
- **Long Words (>10 chars)**: 4.4% of text
- **Vocabulary Richness (Yule's K)**: 106.2 (indicates rich, varied vocabulary)
- **Hapax Ratio**: 17.9% (words appearing only once per document)

### Syntactic Features
- **Average Sentence Length**: 28.0 words (scholarly, complex prose)
- **Sentence Length Variation (std)**: 36.5 (high variability - mixes short and long)
- **Clauses per Sentence**: 1.85 (moderate complexity)
- **Subordinate Clause Ratio**: 2.0% (uses subordination judiciously)
- **Parenthetical Density**: 3.69 per 100 words (heavy parenthetical style)

### Discourse Features
- **Connective Density**: 0.58 per 100 words
- **Hedging Density**: 0.43 per 100 words (relatively low - writes with confidence)
- **Certainty Density**: 0.22 per 100 words

**Connective Distribution:**
| Type | Count | Percentage |
|------|-------|------------|
| Adversative (but, however) | 850 | 33.2% |
| Temporal (first, then) | 717 | 28.0% |
| Causal (because, thus) | 519 | 20.3% |
| Additive (also, furthermore) | 473 | 18.5% |

**Key Finding**: High use of adversative connectives (however, but, nevertheless) - characteristic of argumentation and nuanced scholarly discourse.

### Academic Features
- **Citation Density**: 0.61 per 100 words
- **First Person Singular (I)**: 0.57 per 100 words
- **First Person Plural (we)**: 0.30 per 100 words
- **Passive Voice Density**: 0.52 per 100 words (moderate - not passive-heavy)
- **Example Markers**: 2,707 total (e.g., for instance, such as)

### Punctuation Profile
| Punctuation | Per 100 Words |
|-------------|---------------|
| Commas | 6.96 |
| Parentheses | 3.69 |
| Colons | 2.11 |
| Semicolons | 0.34 |
| Dashes | 0.30 |

**Key Finding**: Heavy use of parentheses and colons. Semicolons used sparingly.

---

## 2. Transliteration Style Guide

### Languages Detected
1. **Tibetan** (Wylie + IAST diacritics for phonetic precision)
2. **Sanskrit** (IAST)
3. **Chinese** (Pinyin with tone marks)
4. **Burmese** (MLC-based romanization)

### Tibetan Transliteration

**Primary System**: Extended Wylie with IAST diacritics for phonetic precision

**Diacritics Used**: ä, ö, ü, ï, ë (German-influenced vowel notation)

**Key Patterns**:
- Uses ḥ for 'a-chung in phonetic transcriptions
- Uses ṅ for ng in precise phonetic contexts
- Maintains Wylie for standard transliteration

**Audience Differences Detected**:
- **Tibetan Specialist**: Uses more technical Old Tibetan terminology
- **Comparative Linguistics**: May simplify or provide glosses

### Sanskrit/IAST

**System**: Full IAST (International Alphabet of Sanskrit Transliteration)

**Common Diacritics**:
- ṅ (velar nasal): 4,229 occurrences
- ḥ (visarga/'a-chung): 3,877 occurrences
- ā (long a): 1,654 occurrences
- ś (palatal sibilant): 749 occurrences

### Chinese

**System**: Pinyin with tone marks

**Total Terms**: 3,903 occurrences across corpus

### Burmese

**System**: MLC-based romanization

**Total Terms**: 11,618 occurrences (significant - reflects comparative work)

---

## 3. Key Style Characteristics

### Nathan's Distinctive Style Features:

1. **Complex but Clear Sentences**
   - Average 28 words per sentence (longer than typical academic prose)
   - High variability (mixes short declarative with long complex sentences)

2. **Heavy Parenthetical Usage**
   - 3.69 parentheses per 100 words
   - Used for citations, asides, and clarifications

3. **Adversative Argumentation**
   - 33% of connectives are adversative (but, however, nevertheless)
   - Characteristic of careful qualification and nuanced claims

4. **Confident Hedging Ratio**
   - Hedging: 0.43 per 100 words
   - Certainty: 0.22 per 100 words
   - Ratio of ~2:1 hedging to certainty (appropriately cautious but not over-hedged)

5. **First Person Usage**
   - Uses "I" more than "we" (0.57 vs 0.30)
   - Direct, personal scholarly voice

6. **Foreign Language Integration**
   - Seamlessly integrates Tibetan, Sanskrit, Chinese, Burmese
   - Uses IAST diacritics for phonetic precision

---

## 4. Files Created/Updated

### Data Files
- `data/curated/documents.jsonl` - 81 English publications
- `data/curated/documents_chinese.jsonl` - 31 publications with Chinese content
- `data/curated/documents_french.jsonl` - 4 French publications
- `data/curated/all_documents.jsonl` - Combined corpus (112 documents)
- `data/curated/curation_report.json` - Detailed curation report

### Style Profile
- `style_profile/rich_stylometrics.json` - Comprehensive style statistics
- `style_profile/transliteration_guide.json` - Language-specific transliteration patterns

### Source Code
- `src/corpus/curate_v2.py` - Intelligent corpus curation
- `src/scoring/rich_stylometrics.py` - Rich stylometric analysis
- `src/rules/transliteration_guide.py` - Transliteration pattern detection

---

## 6. Audience-Specific Differences

Analysis of 77 comparative vs 35 Tibetan specialist papers reveals measurable differences:

| Feature | Comparative | Tibetan Specialist |
|---------|-------------|-------------------|
| First person "I" | 0.35% | **0.61%** |
| First person "we" | 0.21% | **0.29%** |
| Adversative connectives | **0.42%** | 0.26% |
| Total words | 601,200 | 274,027 |

**Interpretation**:
- **Comparative papers**: More argumentative style (higher adversatives like "however", "but")
- **Specialist papers**: More personal/discursive style (higher first-person usage)
- Top content words differ: comparative includes "burmese", "chinese"; specialist includes "speaker", "sound"

---

## 5. Remaining Work

### Immediate Next Steps:
1. **Refine language detection** - Chinese-detected documents are mostly English with Chinese examples
2. **Build transliteration converter** - Software to convert between schemes (e.g., generic Wylie → Nathan's 2019 book conventions)
3. **Audience-specific style profiles** - Generate separate profiles for comparative vs specialist writing

### Future Enhancements:
1. **LLM-assisted revision** - Use the style profile to power revision suggestions
2. **Diachronic deep-dive** - Track style evolution year by year
3. **Genre-specific guides** - Different style recommendations for reviews vs articles vs book chapters

---

## 7. Questions for You

1. **Transliteration converter**: Should I build software to automatically convert between Wylie ↔ your 2019 book phonemic notation (ṅ, ḫ, č, etc.)?

2. **LLM revision suggestions**: The last pending todo is "minimal-reviser" - should I implement this now using the style profile to generate targeted revision suggestions?

3. **Testing**: Would you like to test the system on a current draft to see how it performs?

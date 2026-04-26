"""
Rich Stylometrics - Deep linguistic feature analysis.

Features:
1. Syntactic features (clause structure, dependency patterns)
2. Morphological features (word formation patterns)
3. Lexical features (vocabulary richness, foreign words)
4. Punctuation and formatting patterns
5. Discourse markers and connectives
6. Academic register features
"""

import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional
import math


@dataclass
class LexicalFeatures:
    """Vocabulary and word-level features."""
    total_words: int = 0
    unique_words: int = 0
    type_token_ratio: float = 0.0
    hapax_legomena: int = 0  # Words appearing only once
    hapax_ratio: float = 0.0
    
    # Word length stats
    avg_word_length: float = 0.0
    long_words_ratio: float = 0.0  # Words > 10 chars
    
    # Vocabulary richness measures
    yules_k: float = 0.0  # Yule's K statistic
    
    # Foreign word usage
    foreign_words: dict = field(default_factory=dict)
    tibetan_terms: list = field(default_factory=list)
    sanskrit_terms: list = field(default_factory=list)
    chinese_terms: list = field(default_factory=list)
    other_language_terms: list = field(default_factory=list)


@dataclass
class SyntacticFeatures:
    """Sentence and clause-level features."""
    # Sentence stats
    total_sentences: int = 0
    avg_sentence_length: float = 0.0
    sentence_length_std: float = 0.0
    
    # Clause complexity (approximated without full parsing)
    avg_clauses_per_sentence: float = 0.0
    subordinate_clause_ratio: float = 0.0
    
    # Sentence types
    declarative_ratio: float = 0.0
    interrogative_ratio: float = 0.0
    
    # Opening patterns
    sentence_starters: dict = field(default_factory=dict)
    
    # Parenthetical usage
    parenthetical_density: float = 0.0  # Per 100 words


@dataclass  
class MorphologicalFeatures:
    """Word formation patterns."""
    # Suffix patterns
    nominalization_suffixes: dict = field(default_factory=dict)  # -tion, -ment, -ness
    verb_forms: dict = field(default_factory=dict)
    
    # Complexity
    prefix_ratio: float = 0.0
    compound_ratio: float = 0.0


@dataclass
class DiscourseFeatures:
    """Connectives and discourse markers."""
    # Connective types
    additive: list = field(default_factory=list)  # and, also, furthermore
    adversative: list = field(default_factory=list)  # but, however, nevertheless
    causal: list = field(default_factory=list)  # because, therefore, thus
    temporal: list = field(default_factory=list)  # first, then, finally
    
    # Frequencies
    connective_density: float = 0.0  # Per 100 words
    connective_distribution: dict = field(default_factory=dict)
    
    # Hedging and certainty
    hedging_density: float = 0.0
    certainty_density: float = 0.0


@dataclass
class AcademicFeatures:
    """Academic writing conventions."""
    # Citation patterns
    citation_density: float = 0.0
    parenthetical_citations: int = 0
    footnote_markers: int = 0
    
    # Evidence language
    example_markers: int = 0
    quotation_density: float = 0.0
    
    # First person usage
    first_person_singular: float = 0.0
    first_person_plural: float = 0.0
    
    # Passive voice
    passive_density: float = 0.0


@dataclass
class PunctuationFeatures:
    """Punctuation and formatting patterns."""
    comma_density: float = 0.0
    semicolon_density: float = 0.0
    colon_density: float = 0.0
    dash_density: float = 0.0
    parenthesis_density: float = 0.0
    quote_density: float = 0.0
    
    # Ratios
    semicolon_to_comma_ratio: float = 0.0
    parenthetical_style: str = ""  # "heavy", "moderate", "light"


@dataclass
class StyleProfile:
    """Complete style profile."""
    document_id: str = ""
    word_count: int = 0
    
    lexical: LexicalFeatures = field(default_factory=LexicalFeatures)
    syntactic: SyntacticFeatures = field(default_factory=SyntacticFeatures)
    morphological: MorphologicalFeatures = field(default_factory=MorphologicalFeatures)
    discourse: DiscourseFeatures = field(default_factory=DiscourseFeatures)
    academic: AcademicFeatures = field(default_factory=AcademicFeatures)
    punctuation: PunctuationFeatures = field(default_factory=PunctuationFeatures)


class RichStyleAnalyzer:
    """Comprehensive style analyzer."""
    
    # Discourse markers by category
    ADDITIVE_MARKERS = {
        'and', 'also', 'furthermore', 'moreover', 'in addition', 'besides',
        'similarly', 'likewise', 'as well', 'too', 'additionally'
    }
    
    ADVERSATIVE_MARKERS = {
        'but', 'however', 'nevertheless', 'nonetheless', 'yet', 'although',
        'though', 'whereas', 'while', 'on the other hand', 'in contrast',
        'conversely', 'despite', 'rather', 'instead', 'notwithstanding'
    }
    
    CAUSAL_MARKERS = {
        'because', 'therefore', 'thus', 'hence', 'so', 'consequently',
        'as a result', 'accordingly', 'for this reason', 'since'
    }
    
    TEMPORAL_MARKERS = {
        'first', 'second', 'third', 'finally', 'then', 'next', 'subsequently',
        'previously', 'before', 'after', 'meanwhile', 'initially', 'ultimately'
    }
    
    # Hedging expressions
    HEDGES = {
        'perhaps', 'possibly', 'probably', 'likely', 'might', 'may', 'could',
        'seem', 'appear', 'suggest', 'indicate', 'tend', 'relatively',
        'somewhat', 'rather', 'fairly', 'roughly', 'approximately'
    }
    
    # Certainty markers
    CERTAINTY = {
        'certainly', 'definitely', 'clearly', 'obviously', 'undoubtedly',
        'must', 'will', 'always', 'never', 'necessarily', 'inevitably'
    }
    
    # Academic nominalization suffixes
    NOMINALIZATION_SUFFIXES = [
        'tion', 'sion', 'ment', 'ness', 'ity', 'ance', 'ence', 'ism', 'ist'
    ]
    
    # Tibetan transliteration patterns (Wylie and common variants)
    TIBETAN_PATTERNS = [
        r"\b[bmdg']?[aeiou]+[ng]?\b",  # Too broad - need refinement
        r"\b(?:bka'|dbu|dge|bstan|'gyur|mgon|bsod|nams|rin|chen|po|dpal|ldan)\b",
        r"\bla\b|\bpa\b|\bba\b|\bma\b|\bna\b|\bda\b",
    ]
    
    # Sanskrit (IAST) patterns
    SANSKRIT_PATTERNS = [
        r'\b\w*[āīūṛṝḷḹēōṃḥṅñṭḍṇśṣ]\w*\b',  # Words with IAST diacritics
    ]
    
    # Chinese pinyin patterns (with tone marks or numbers)
    CHINESE_PATTERNS = [
        r'\b[A-Za-z]+[āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ][a-z]*\b',
    ]
    
    def __init__(self):
        self.profiles: list[StyleProfile] = []
    
    def analyze_text(self, text: str, doc_id: str = "") -> StyleProfile:
        """Analyze a single text and return its style profile."""
        profile = StyleProfile(document_id=doc_id)
        
        # Tokenize
        words = self._tokenize_words(text)
        sentences = self._tokenize_sentences(text)
        
        profile.word_count = len(words)
        
        # Analyze each dimension
        profile.lexical = self._analyze_lexical(words, text)
        profile.syntactic = self._analyze_syntactic(sentences, words)
        profile.morphological = self._analyze_morphological(words)
        profile.discourse = self._analyze_discourse(text, words)
        profile.academic = self._analyze_academic(text, words)
        profile.punctuation = self._analyze_punctuation(text, words)
        
        return profile
    
    def _tokenize_words(self, text: str) -> list[str]:
        """Tokenize into words."""
        # Remove URLs and email addresses
        text = re.sub(r'https?://\S+', '', text)
        text = re.sub(r'\S+@\S+', '', text)
        
        # Extract words
        words = re.findall(r'\b[a-zA-Z\']+\b', text.lower())
        return words
    
    def _tokenize_sentences(self, text: str) -> list[str]:
        """Tokenize into sentences."""
        # Simple sentence splitting (could use spaCy for better results)
        sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z])', text)
        return [s.strip() for s in sentences if len(s.strip()) > 10]
    
    def _analyze_lexical(self, words: list[str], text: str) -> LexicalFeatures:
        """Analyze vocabulary features."""
        features = LexicalFeatures()
        
        if not words:
            return features
        
        features.total_words = len(words)
        word_counts = Counter(words)
        features.unique_words = len(word_counts)
        
        # Type-token ratio
        features.type_token_ratio = features.unique_words / features.total_words
        
        # Hapax legomena (words appearing only once)
        features.hapax_legomena = sum(1 for w, c in word_counts.items() if c == 1)
        features.hapax_ratio = features.hapax_legomena / features.total_words
        
        # Word length
        word_lengths = [len(w) for w in words]
        features.avg_word_length = sum(word_lengths) / len(word_lengths)
        features.long_words_ratio = sum(1 for l in word_lengths if l > 10) / len(words)
        
        # Yule's K (vocabulary richness)
        features.yules_k = self._calculate_yules_k(word_counts)
        
        # Foreign terms
        features.tibetan_terms = self._extract_tibetan_terms(text)
        features.sanskrit_terms = self._extract_sanskrit_terms(text)
        features.chinese_terms = self._extract_chinese_terms(text)
        
        features.foreign_words = {
            'tibetan': len(features.tibetan_terms),
            'sanskrit': len(features.sanskrit_terms),
            'chinese': len(features.chinese_terms),
        }
        
        return features
    
    def _calculate_yules_k(self, word_counts: Counter) -> float:
        """Calculate Yule's K statistic for vocabulary richness."""
        N = sum(word_counts.values())
        if N == 0:
            return 0.0
        
        # Group by frequency
        freq_of_freq = Counter(word_counts.values())
        
        # Calculate M1 and M2
        M1 = N
        M2 = sum(freq * freq * count for freq, count in freq_of_freq.items())
        
        if M1 == 0:
            return 0.0
        
        K = 10000 * (M2 - M1) / (M1 * M1)
        return K
    
    def _extract_tibetan_terms(self, text: str) -> list[str]:
        """Extract Tibetan terms (Wylie transliteration)."""
        # Common Tibetan terms and syllables in academic texts
        tibetan_words = set()
        
        # Look for common Tibetan patterns
        patterns = [
            r'\b(?:bka\'|dbu|dge|bstan|\'gyur|mgon|bsod|nams|rin|chen|po|dpal|ldan)\b',
            r'\b(?:rnam|thar|gter|ma|chos|lugs|bla|med|rdo|rje|sems|dpa\')\b',
            r'\b(?:skar|khung|drang|srong|btsan|sgam|khri|srong|lde|btsan)\b',
            r'\b(?:bod|yig|skad|tshig|mdzod|bka\'|bgyur|bstan|\'gyur)\b',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            tibetan_words.update(matches)
        
        return list(tibetan_words)[:50]  # Limit to 50
    
    def _extract_sanskrit_terms(self, text: str) -> list[str]:
        """Extract Sanskrit terms (IAST transliteration)."""
        # Look for words with IAST diacritics
        pattern = r'\b\w*[āīūṛṝḷḹēōṃḥṅñṭḍṇśṣĀĪŪṚṜḶḸĒŌṂḤṄÑṬḌṆŚṢ]\w*\b'
        matches = re.findall(pattern, text)
        return list(set(matches))[:50]
    
    def _extract_chinese_terms(self, text: str) -> list[str]:
        """Extract Chinese pinyin terms."""
        # Pinyin with tone marks
        pattern = r'\b[A-Za-z]*[āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ][a-zA-Z]*\b'
        matches = re.findall(pattern, text)
        return list(set(matches))[:50]
    
    def _analyze_syntactic(self, sentences: list[str], words: list[str]) -> SyntacticFeatures:
        """Analyze syntactic features."""
        features = SyntacticFeatures()
        
        if not sentences:
            return features
        
        features.total_sentences = len(sentences)
        
        # Sentence length stats
        sent_lengths = [len(s.split()) for s in sentences]
        features.avg_sentence_length = sum(sent_lengths) / len(sent_lengths)
        
        # Standard deviation
        mean = features.avg_sentence_length
        variance = sum((l - mean) ** 2 for l in sent_lengths) / len(sent_lengths)
        features.sentence_length_std = math.sqrt(variance)
        
        # Subordinate clause markers
        subordinators = {'although', 'because', 'since', 'while', 'when', 'if', 'unless', 
                        'whereas', 'though', 'after', 'before', 'until', 'that', 'which', 'who'}
        
        subordinate_count = sum(1 for w in words if w.lower() in subordinators)
        features.subordinate_clause_ratio = subordinate_count / len(words) if words else 0
        
        # Approximate clauses per sentence
        clause_markers = subordinators | {',', 'and', 'but', 'or'}
        total_clauses = 0
        for sent in sentences:
            clauses = 1 + sum(1 for marker in clause_markers if f' {marker} ' in sent.lower())
            total_clauses += clauses
        features.avg_clauses_per_sentence = total_clauses / len(sentences)
        
        # Sentence starters
        starters = Counter()
        for sent in sentences:
            first_word = sent.split()[0].lower() if sent.split() else ""
            if first_word:
                starters[first_word] += 1
        features.sentence_starters = dict(starters.most_common(20))
        
        # Parenthetical usage
        paren_count = sum(1 for c in ''.join(sentences) if c == '(')
        features.parenthetical_density = (paren_count / len(words)) * 100 if words else 0
        
        return features
    
    def _analyze_morphological(self, words: list[str]) -> MorphologicalFeatures:
        """Analyze morphological features."""
        features = MorphologicalFeatures()
        
        if not words:
            return features
        
        # Nominalization suffixes
        suffix_counts = defaultdict(int)
        for suffix in self.NOMINALIZATION_SUFFIXES:
            count = sum(1 for w in words if w.endswith(suffix))
            if count > 0:
                suffix_counts[suffix] = count
        features.nominalization_suffixes = dict(suffix_counts)
        
        # Verb forms
        verb_forms = defaultdict(int)
        for w in words:
            if w.endswith('ing'):
                verb_forms['present_participle'] += 1
            elif w.endswith('ed'):
                verb_forms['past'] += 1
            elif w.endswith('s') and len(w) > 3:
                verb_forms['third_person'] += 1
        features.verb_forms = dict(verb_forms)
        
        # Prefix ratio (words starting with common prefixes)
        prefixes = {'un', 're', 'pre', 'dis', 'mis', 'over', 'under', 'non', 'anti', 'sub'}
        prefix_count = sum(1 for w in words if any(w.startswith(p) for p in prefixes))
        features.prefix_ratio = prefix_count / len(words)
        
        return features
    
    def _analyze_discourse(self, text: str, words: list[str]) -> DiscourseFeatures:
        """Analyze discourse features."""
        features = DiscourseFeatures()
        
        if not words:
            return features
        
        text_lower = text.lower()
        word_set = set(words)
        
        # Count connectives by type
        def count_markers(markers):
            return sum(1 for m in markers if m in word_set or f' {m} ' in text_lower)
        
        additive_count = count_markers(self.ADDITIVE_MARKERS)
        adversative_count = count_markers(self.ADVERSATIVE_MARKERS)
        causal_count = count_markers(self.CAUSAL_MARKERS)
        temporal_count = count_markers(self.TEMPORAL_MARKERS)
        
        total_connectives = additive_count + adversative_count + causal_count + temporal_count
        
        features.connective_density = (total_connectives / len(words)) * 100
        features.connective_distribution = {
            'additive': additive_count,
            'adversative': adversative_count,
            'causal': causal_count,
            'temporal': temporal_count,
        }
        
        # Hedging
        hedge_count = sum(1 for w in words if w in self.HEDGES)
        features.hedging_density = (hedge_count / len(words)) * 100
        
        # Certainty
        certainty_count = sum(1 for w in words if w in self.CERTAINTY)
        features.certainty_density = (certainty_count / len(words)) * 100
        
        return features
    
    def _analyze_academic(self, text: str, words: list[str]) -> AcademicFeatures:
        """Analyze academic writing features."""
        features = AcademicFeatures()
        
        if not words:
            return features
        
        # Citation patterns
        # Parenthetical citations: (Author YYYY) or (Author YYYY: NN)
        paren_citations = len(re.findall(r'\([A-Z][a-z]+ \d{4}[ab]?(?::\s*\d+)?\)', text))
        features.parenthetical_citations = paren_citations
        
        # Footnote markers
        features.footnote_markers = len(re.findall(r'[¹²³⁴⁵⁶⁷⁸⁹⁰]+|\[\d+\]', text))
        
        features.citation_density = ((paren_citations + features.footnote_markers) / len(words)) * 100
        
        # Example markers
        example_patterns = [r'\be\.g\.', r'\bfor example', r'\bfor instance', r'\bsuch as', r'\bcf\.']
        features.example_markers = sum(len(re.findall(p, text, re.IGNORECASE)) for p in example_patterns)
        
        # First person usage
        i_words = {'i', 'me', 'my', 'mine', 'myself'}
        we_words = {'we', 'us', 'our', 'ours', 'ourselves'}
        
        i_count = sum(1 for w in words if w in i_words)
        we_count = sum(1 for w in words if w in we_words)
        
        features.first_person_singular = (i_count / len(words)) * 100
        features.first_person_plural = (we_count / len(words)) * 100
        
        # Passive voice (simple approximation)
        passive_patterns = [
            r'\b(?:is|are|was|were|been|being)\s+\w+ed\b',
            r'\bby\s+(?:the|a|an)\b',
        ]
        passive_count = sum(len(re.findall(p, text)) for p in passive_patterns)
        features.passive_density = (passive_count / len(words)) * 100
        
        return features
    
    def _analyze_punctuation(self, text: str, words: list[str]) -> PunctuationFeatures:
        """Analyze punctuation features."""
        features = PunctuationFeatures()
        
        if not words:
            return features
        
        word_count = len(words)
        
        # Count punctuation
        commas = text.count(',')
        semicolons = text.count(';')
        colons = text.count(':')
        dashes = text.count('—') + text.count('–') + text.count(' - ')
        parens = text.count('(')
        quotes = text.count('"') + text.count("'") + text.count('\u201c') + text.count('\u2019')
        
        # Densities per 100 words
        features.comma_density = (commas / word_count) * 100
        features.semicolon_density = (semicolons / word_count) * 100
        features.colon_density = (colons / word_count) * 100
        features.dash_density = (dashes / word_count) * 100
        features.parenthesis_density = (parens / word_count) * 100
        features.quote_density = (quotes / word_count) * 100
        
        # Ratios
        features.semicolon_to_comma_ratio = semicolons / commas if commas > 0 else 0
        
        # Parenthetical style
        if features.parenthesis_density > 3:
            features.parenthetical_style = "heavy"
        elif features.parenthesis_density > 1:
            features.parenthetical_style = "moderate"
        else:
            features.parenthetical_style = "light"
        
        return features
    
    def analyze_corpus(self, corpus_path: Path) -> dict:
        """Analyze entire corpus and generate aggregate profile."""
        corpus_path = Path(corpus_path)
        
        profiles = []
        with open(corpus_path, 'r', encoding='utf-8') as f:
            for line in f:
                doc = json.loads(line)
                profile = self.analyze_text(doc['text'], doc.get('id', ''))
                profiles.append(profile)
        
        self.profiles = profiles
        return self._aggregate_profiles(profiles)
    
    def _aggregate_profiles(self, profiles: list[StyleProfile]) -> dict:
        """Aggregate multiple profiles into summary statistics."""
        if not profiles:
            return {}
        
        # Calculate means across all profiles
        total_words = sum(p.word_count for p in profiles)
        
        aggregate = {
            'document_count': len(profiles),
            'total_words': total_words,
            'lexical': {
                'avg_type_token_ratio': sum(p.lexical.type_token_ratio for p in profiles) / len(profiles),
                'avg_hapax_ratio': sum(p.lexical.hapax_ratio for p in profiles) / len(profiles),
                'avg_word_length': sum(p.lexical.avg_word_length for p in profiles) / len(profiles),
                'avg_long_words_ratio': sum(p.lexical.long_words_ratio for p in profiles) / len(profiles),
                'avg_yules_k': sum(p.lexical.yules_k for p in profiles) / len(profiles),
                'tibetan_terms_total': sum(len(p.lexical.tibetan_terms) for p in profiles),
                'sanskrit_terms_total': sum(len(p.lexical.sanskrit_terms) for p in profiles),
                'chinese_terms_total': sum(len(p.lexical.chinese_terms) for p in profiles),
            },
            'syntactic': {
                'avg_sentence_length': sum(p.syntactic.avg_sentence_length for p in profiles) / len(profiles),
                'avg_sentence_length_std': sum(p.syntactic.sentence_length_std for p in profiles) / len(profiles),
                'avg_clauses_per_sentence': sum(p.syntactic.avg_clauses_per_sentence for p in profiles) / len(profiles),
                'avg_subordinate_clause_ratio': sum(p.syntactic.subordinate_clause_ratio for p in profiles) / len(profiles),
                'avg_parenthetical_density': sum(p.syntactic.parenthetical_density for p in profiles) / len(profiles),
            },
            'discourse': {
                'avg_connective_density': sum(p.discourse.connective_density for p in profiles) / len(profiles),
                'avg_hedging_density': sum(p.discourse.hedging_density for p in profiles) / len(profiles),
                'avg_certainty_density': sum(p.discourse.certainty_density for p in profiles) / len(profiles),
                'connective_totals': {
                    'additive': sum(p.discourse.connective_distribution.get('additive', 0) for p in profiles),
                    'adversative': sum(p.discourse.connective_distribution.get('adversative', 0) for p in profiles),
                    'causal': sum(p.discourse.connective_distribution.get('causal', 0) for p in profiles),
                    'temporal': sum(p.discourse.connective_distribution.get('temporal', 0) for p in profiles),
                },
            },
            'academic': {
                'avg_citation_density': sum(p.academic.citation_density for p in profiles) / len(profiles),
                'avg_first_person_singular': sum(p.academic.first_person_singular for p in profiles) / len(profiles),
                'avg_first_person_plural': sum(p.academic.first_person_plural for p in profiles) / len(profiles),
                'avg_passive_density': sum(p.academic.passive_density for p in profiles) / len(profiles),
                'total_example_markers': sum(p.academic.example_markers for p in profiles),
            },
            'punctuation': {
                'avg_comma_density': sum(p.punctuation.comma_density for p in profiles) / len(profiles),
                'avg_semicolon_density': sum(p.punctuation.semicolon_density for p in profiles) / len(profiles),
                'avg_colon_density': sum(p.punctuation.colon_density for p in profiles) / len(profiles),
                'avg_dash_density': sum(p.punctuation.dash_density for p in profiles) / len(profiles),
                'avg_parenthesis_density': sum(p.punctuation.parenthesis_density for p in profiles) / len(profiles),
            },
        }
        
        return aggregate


def main():
    """Run rich stylometric analysis."""
    import sys
    
    corpus_path = Path("data/curated/documents.jsonl")
    if len(sys.argv) > 1:
        corpus_path = Path(sys.argv[1])
    
    print(f"Running rich stylometric analysis on: {corpus_path}")
    
    analyzer = RichStyleAnalyzer()
    aggregate = analyzer.analyze_corpus(corpus_path)
    
    # Save results
    output_dir = Path("style_profile")
    output_dir.mkdir(exist_ok=True)
    
    with open(output_dir / "rich_stylometrics.json", 'w', encoding='utf-8') as f:
        json.dump(aggregate, f, indent=2, ensure_ascii=False)
    
    # Print summary
    print(f"\n{'='*60}")
    print("RICH STYLOMETRIC ANALYSIS")
    print(f"{'='*60}")
    print(f"Documents analyzed: {aggregate['document_count']}")
    print(f"Total words: {aggregate['total_words']:,}")
    
    print(f"\nLEXICAL FEATURES:")
    print(f"  Type-token ratio: {aggregate['lexical']['avg_type_token_ratio']:.3f}")
    print(f"  Average word length: {aggregate['lexical']['avg_word_length']:.2f} chars")
    print(f"  Vocabulary richness (Yule's K): {aggregate['lexical']['avg_yules_k']:.2f}")
    print(f"  Foreign terms found:")
    print(f"    Tibetan: {aggregate['lexical']['tibetan_terms_total']}")
    print(f"    Sanskrit: {aggregate['lexical']['sanskrit_terms_total']}")
    print(f"    Chinese: {aggregate['lexical']['chinese_terms_total']}")
    
    print(f"\nSYNTACTIC FEATURES:")
    print(f"  Average sentence length: {aggregate['syntactic']['avg_sentence_length']:.1f} words")
    print(f"  Sentence length variation (std): {aggregate['syntactic']['avg_sentence_length_std']:.1f}")
    print(f"  Clauses per sentence: {aggregate['syntactic']['avg_clauses_per_sentence']:.2f}")
    print(f"  Subordinate clause ratio: {aggregate['syntactic']['avg_subordinate_clause_ratio']:.3f}")
    
    print(f"\nDISCOURSE FEATURES:")
    print(f"  Connective density: {aggregate['discourse']['avg_connective_density']:.2f} per 100 words")
    print(f"  Hedging density: {aggregate['discourse']['avg_hedging_density']:.2f} per 100 words")
    print(f"  Certainty density: {aggregate['discourse']['avg_certainty_density']:.2f} per 100 words")
    ct = aggregate['discourse']['connective_totals']
    total = sum(ct.values())
    if total > 0:
        print(f"  Connective distribution:")
        print(f"    Additive: {ct['additive']} ({ct['additive']/total*100:.1f}%)")
        print(f"    Adversative: {ct['adversative']} ({ct['adversative']/total*100:.1f}%)")
        print(f"    Causal: {ct['causal']} ({ct['causal']/total*100:.1f}%)")
        print(f"    Temporal: {ct['temporal']} ({ct['temporal']/total*100:.1f}%)")
    
    print(f"\nACADEMIC FEATURES:")
    print(f"  Citation density: {aggregate['academic']['avg_citation_density']:.2f} per 100 words")
    print(f"  First person singular (I): {aggregate['academic']['avg_first_person_singular']:.2f} per 100 words")
    print(f"  First person plural (we): {aggregate['academic']['avg_first_person_plural']:.2f} per 100 words")
    print(f"  Passive voice density: {aggregate['academic']['avg_passive_density']:.2f} per 100 words")
    
    print(f"\nPUNCTUATION FEATURES (per 100 words):")
    print(f"  Commas: {aggregate['punctuation']['avg_comma_density']:.2f}")
    print(f"  Semicolons: {aggregate['punctuation']['avg_semicolon_density']:.2f}")
    print(f"  Colons: {aggregate['punctuation']['avg_colon_density']:.2f}")
    print(f"  Dashes: {aggregate['punctuation']['avg_dash_density']:.2f}")
    print(f"  Parentheses: {aggregate['punctuation']['avg_parenthesis_density']:.2f}")
    
    print(f"\nResults saved to: {output_dir / 'rich_stylometrics.json'}")


if __name__ == "__main__":
    main()

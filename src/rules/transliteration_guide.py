"""
Transliteration Style Guide Generator

Analyzes Nathan's corpus to document actual transliteration practices for:
- Tibetan (Wylie, phonetic, diacritics)
- Sanskrit (IAST, Harvard-Kyoto, simplified)
- Chinese (Pinyin with/without tones, Wade-Giles)
- Burmese (various romanizations)

Also tracks:
- Differences by audience (comparative vs specialist)
- Evolution over time
- Conversion rules between schemes
"""

import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional


@dataclass
class TransliterationPractice:
    """Documented transliteration practice for a language."""
    language: str
    
    # Scheme detection
    primary_scheme: str = ""
    alternative_schemes: list = field(default_factory=list)
    
    # Character inventory
    characters_used: Counter = field(default_factory=Counter)
    diacritics_used: Counter = field(default_factory=Counter)
    
    # Common terms
    frequent_terms: dict = field(default_factory=dict)
    
    # By audience
    by_audience: dict = field(default_factory=dict)  # specialist vs comparative
    
    # By period
    by_period: dict = field(default_factory=dict)  # early, middle, recent
    
    # Notes and recommendations
    notes: list = field(default_factory=list)


@dataclass
class StyleGuide:
    """Complete transliteration style guide."""
    tibetan: TransliterationPractice = field(default_factory=lambda: TransliterationPractice(language='tibetan'))
    sanskrit: TransliterationPractice = field(default_factory=lambda: TransliterationPractice(language='sanskrit'))
    chinese: TransliterationPractice = field(default_factory=lambda: TransliterationPractice(language='chinese'))
    burmese: TransliterationPractice = field(default_factory=lambda: TransliterationPractice(language='burmese'))
    other: TransliterationPractice = field(default_factory=lambda: TransliterationPractice(language='other'))
    
    # Cross-language patterns
    general_notes: list = field(default_factory=list)


class TransliterationAnalyzer:
    """Analyze transliteration practices across a corpus."""
    
    # Tibetan Wylie consonants and vowels
    WYLIE_CONSONANTS = set('kkhgngcchjthdnpphbmtsztswzhzydrlshsa\'')
    WYLIE_VOWELS = set('aeiou')
    WYLIE_FINALS = {'s', 'g', 'd', 'b', 'ng', 'n', 'm', 'r', 'l', "'"}
    
    # Common Tibetan terms (for detection)
    TIBETAN_TERMS = {
        # Religious/philosophical
        'bka', 'dbu', 'dge', 'bstan', 'gyur', 'mgon', 'bsod', 'nams', 'rin', 'chen',
        'dpal', 'ldan', 'rnam', 'thar', 'gter', 'chos', 'lugs', 'bla', 'rdo', 'rje',
        'sems', 'dpa', 'byang', 'chub', 'sangs', 'rgyas', 'bcom', 'ldan', 'das',
        # Historical
        'btsan', 'po', 'khri', 'srong', 'lde', 'ral', 'pa', 'can', 'glang', 'dar',
        'skar', 'khung', 'drang', 'sgam', 'mang', 'yum', 'brtan',
        # Linguistic
        'bod', 'yig', 'skad', 'tshig', 'mdzod', 'sgra', 'brda', 'dag', 'ming',
        # Grammatical
        'las', 'kyi', 'gyis', 'gyi', 'yi', 'dang', 'ni', 'yang', 'kyang',
    }
    
    # Sanskrit IAST diacritics
    IAST_CHARS = set('āīūṛṝḷḹēōṃḥṅñṭḍṇśṣĀĪŪṚṜḶḸĒŌṂḤṄÑṬḌṆŚṢ')
    
    # Chinese pinyin tone marks
    PINYIN_TONES = set('āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜĀÁǍÀĒÉĚÈĪÍǏÌŌÓǑÒŪÚǓÙǕǗǙǛ')
    
    # Burmese romanization patterns
    BURMESE_PATTERNS = [
        r'\bkyaw\b', r'\bmyint\b', r'\bthu\b', r'\bsoe\b', r'\bwin\b',
        r'\bpyi\b', r'\bdaw\b', r'\bkon\b', r'\bbaung\b',
    ]
    
    def __init__(self):
        self.guide = StyleGuide()
        self.documents = []
    
    def analyze_corpus(self, corpus_path: Path) -> StyleGuide:
        """Analyze entire corpus for transliteration patterns."""
        corpus_path = Path(corpus_path)
        
        with open(corpus_path, 'r', encoding='utf-8') as f:
            for line in f:
                doc = json.loads(line)
                self.documents.append(doc)
                self._analyze_document(doc)
        
        # Compile findings
        self._compile_guide()
        
        return self.guide
    
    def _analyze_document(self, doc: dict) -> None:
        """Analyze a single document."""
        text = doc.get('text', '')
        year = doc.get('year')
        title = doc.get('title', '').lower()
        
        # Determine audience (heuristic)
        audience = self._infer_audience(title, text)
        
        # Determine period
        period = self._get_period(year)
        
        # Analyze each language
        self._analyze_tibetan(text, audience, period)
        self._analyze_sanskrit(text, audience, period)
        self._analyze_chinese(text, audience, period)
        self._analyze_burmese(text, audience, period)
    
    def _infer_audience(self, title: str, text: str) -> str:
        """Infer target audience from title and content."""
        # Comparative linguistics indicators
        comparative_keywords = [
            'comparative', 'sino-tibetan', 'trans-himalayan', 'burmese',
            'chinese', 'proto', 'reconstruction', 'sound law', 'phonology',
            'etymology', 'austroasiatic', 'hmong', 'lolo',
        ]
        
        # Tibetan specialist indicators
        tibetan_keywords = [
            'old tibetan', 'tibetan verb', 'tibetan grammar', 'dunhuang',
            'chronicle', 'annals', 'tibetan manuscript', 'wylie',
        ]
        
        text_lower = text[:5000].lower()
        title_lower = title.lower()
        
        comparative_score = sum(1 for kw in comparative_keywords if kw in title_lower or kw in text_lower)
        tibetan_score = sum(1 for kw in tibetan_keywords if kw in title_lower or kw in text_lower)
        
        if comparative_score > tibetan_score:
            return 'comparative'
        else:
            return 'tibetan_specialist'
    
    def _get_period(self, year: Optional[int]) -> str:
        """Categorize year into period."""
        if not year:
            return 'unknown'
        if year < 2010:
            return 'early'
        elif year < 2018:
            return 'middle'
        else:
            return 'recent'
    
    def _analyze_tibetan(self, text: str, audience: str, period: str) -> None:
        """Analyze Tibetan transliteration in text."""
        # Find potential Wylie sequences
        # Pattern: consonant clusters followed by vowels, possible finals
        wylie_pattern = r"\b[bmdg']?[kgncjtdpbmtszdnlrszwy']+[aeiou]+[ngdbrls']*\b"
        
        matches = re.findall(wylie_pattern, text.lower())
        
        # Filter to likely Tibetan terms
        tibetan_matches = []
        for m in matches:
            # Check if it contains Tibetan-specific clusters
            if any(cluster in m for cluster in ['bk', 'mk', 'sk', 'br', 'dr', 'gr', 'pr', 'sr', 'ng', "'"]):
                tibetan_matches.append(m)
            elif m in self.TIBETAN_TERMS:
                tibetan_matches.append(m)
        
        # Update practice
        for term in tibetan_matches:
            self.guide.tibetan.frequent_terms[term] = self.guide.tibetan.frequent_terms.get(term, 0) + 1
        
        # Track by audience and period
        if audience not in self.guide.tibetan.by_audience:
            self.guide.tibetan.by_audience[audience] = Counter()
        self.guide.tibetan.by_audience[audience].update(tibetan_matches)
        
        if period not in self.guide.tibetan.by_period:
            self.guide.tibetan.by_period[period] = Counter()
        self.guide.tibetan.by_period[period].update(tibetan_matches)
        
        # Check for diacritics (non-Wylie conventions)
        diacritics_found = set()
        for char in text:
            if char in 'āīūṛṝḷḹēōṃḥṅñṭḍṇśṣ':
                # These are Sanskrit IAST, not Tibetan
                pass
            elif char in 'äëïöü':
                # Umlauts sometimes used in Tibetan
                diacritics_found.add(char)
        
        if diacritics_found:
            self.guide.tibetan.diacritics_used.update(diacritics_found)
    
    def _analyze_sanskrit(self, text: str, audience: str, period: str) -> None:
        """Analyze Sanskrit/IAST transliteration."""
        # Find words with IAST diacritics
        iast_pattern = r'\b\w*[āīūṛṝḷḹēōṃḥṅñṭḍṇśṣĀĪŪṚṜḶḸĒŌṂḤṄÑṬḌṆŚṢ]\w*\b'
        matches = re.findall(iast_pattern, text)
        
        for term in matches:
            self.guide.sanskrit.frequent_terms[term] = self.guide.sanskrit.frequent_terms.get(term, 0) + 1
            
            # Track specific diacritics
            for char in term:
                if char in self.IAST_CHARS:
                    self.guide.sanskrit.diacritics_used[char] += 1
        
        # Track by audience
        if audience not in self.guide.sanskrit.by_audience:
            self.guide.sanskrit.by_audience[audience] = Counter()
        self.guide.sanskrit.by_audience[audience].update(matches)
        
        if period not in self.guide.sanskrit.by_period:
            self.guide.sanskrit.by_period[period] = Counter()
        self.guide.sanskrit.by_period[period].update(matches)
    
    def _analyze_chinese(self, text: str, audience: str, period: str) -> None:
        """Analyze Chinese romanization (Pinyin, Wade-Giles, etc.)."""
        # Find words with pinyin tone marks
        pinyin_pattern = r'\b[A-Za-z]*[āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜĀÁǍÀĒÉĚÈĪÍǏÌŌÓǑÒŪÚǓÙǕǗǙǛ][a-zA-Z]*\b'
        matches = re.findall(pinyin_pattern, text)
        
        for term in matches:
            self.guide.chinese.frequent_terms[term] = self.guide.chinese.frequent_terms.get(term, 0) + 1
            
            # Track tone marks
            for char in term:
                if char in self.PINYIN_TONES:
                    self.guide.chinese.diacritics_used[char] += 1
        
        # Look for Wade-Giles patterns (apostrophes after consonants)
        wade_giles_pattern = r"\b[a-z]+'[a-z]+\b"
        wg_matches = re.findall(wade_giles_pattern, text.lower())
        
        # Track by audience
        if audience not in self.guide.chinese.by_audience:
            self.guide.chinese.by_audience[audience] = Counter()
        self.guide.chinese.by_audience[audience].update(matches)
        
        if period not in self.guide.chinese.by_period:
            self.guide.chinese.by_period[period] = Counter()
        self.guide.chinese.by_period[period].update(matches)
    
    def _analyze_burmese(self, text: str, audience: str, period: str) -> None:
        """Analyze Burmese romanization."""
        # Common Burmese syllable patterns
        burmese_syllables = [
            'kyaw', 'myint', 'aung', 'win', 'htun', 'soe', 'thu', 'zaw',
            'mya', 'nwe', 'hla', 'aye', 'khin', 'naing', 'san', 'tun',
            'pyi', 'daw', 'gyi', 'lay', 'wai', 'cho', 'min', 'maung',
        ]
        
        text_lower = text.lower()
        
        for syllable in burmese_syllables:
            pattern = rf'\b\w*{syllable}\w*\b'
            matches = re.findall(pattern, text_lower)
            for m in matches:
                self.guide.burmese.frequent_terms[m] = self.guide.burmese.frequent_terms.get(m, 0) + 1
    
    def _compile_guide(self) -> None:
        """Compile analysis into style guide recommendations."""
        
        # Tibetan analysis
        self.guide.tibetan.primary_scheme = "Wylie"
        
        tibetan_notes = []
        
        # Check for diacritics usage
        if self.guide.tibetan.diacritics_used:
            tibetan_notes.append(f"Uses diacritics: {dict(self.guide.tibetan.diacritics_used)}")
        
        # Check audience differences
        comp_terms = self.guide.tibetan.by_audience.get('comparative', Counter())
        spec_terms = self.guide.tibetan.by_audience.get('tibetan_specialist', Counter())
        
        if comp_terms and spec_terms:
            # Find terms used differently
            comp_unique = set(comp_terms.keys()) - set(spec_terms.keys())
            spec_unique = set(spec_terms.keys()) - set(comp_terms.keys())
            
            if comp_unique:
                tibetan_notes.append(f"Comparative-only terms: {list(comp_unique)[:10]}")
            if spec_unique:
                tibetan_notes.append(f"Specialist-only terms: {list(spec_unique)[:10]}")
        
        # Check period evolution
        early = self.guide.tibetan.by_period.get('early', Counter())
        recent = self.guide.tibetan.by_period.get('recent', Counter())
        
        if early and recent:
            early_unique = set(early.keys()) - set(recent.keys())
            recent_unique = set(recent.keys()) - set(early.keys())
            
            if early_unique or recent_unique:
                tibetan_notes.append("Transliteration practices have evolved over time")
        
        self.guide.tibetan.notes = tibetan_notes
        
        # Sanskrit analysis
        self.guide.sanskrit.primary_scheme = "IAST"
        
        sanskrit_notes = []
        diacritics = self.guide.sanskrit.diacritics_used
        if diacritics:
            top_diacritics = diacritics.most_common(10)
            sanskrit_notes.append(f"Most common IAST diacritics: {top_diacritics}")
        
        self.guide.sanskrit.notes = sanskrit_notes
        
        # Chinese analysis
        if self.guide.chinese.diacritics_used:
            self.guide.chinese.primary_scheme = "Pinyin (with tone marks)"
        else:
            self.guide.chinese.primary_scheme = "Pinyin (without tone marks)"
        
        chinese_notes = []
        if self.guide.chinese.frequent_terms:
            top_terms = Counter(self.guide.chinese.frequent_terms).most_common(20)
            chinese_notes.append(f"Common romanized terms: {[t[0] for t in top_terms]}")
        
        self.guide.chinese.notes = chinese_notes
        
        # Burmese analysis
        if self.guide.burmese.frequent_terms:
            self.guide.burmese.primary_scheme = "MLC-based"
            burmese_notes = []
            top_terms = Counter(self.guide.burmese.frequent_terms).most_common(20)
            burmese_notes.append(f"Common terms: {[t[0] for t in top_terms]}")
            self.guide.burmese.notes = burmese_notes
    
    def generate_report(self) -> dict:
        """Generate a comprehensive report."""
        report = {
            'summary': {
                'documents_analyzed': len(self.documents),
                'languages_found': [],
            },
            'tibetan': {
                'primary_scheme': self.guide.tibetan.primary_scheme,
                'total_terms_found': sum(self.guide.tibetan.frequent_terms.values()),
                'unique_terms': len(self.guide.tibetan.frequent_terms),
                'top_terms': Counter(self.guide.tibetan.frequent_terms).most_common(30),
                'diacritics_used': dict(self.guide.tibetan.diacritics_used),
                'by_audience': {k: v.most_common(10) for k, v in self.guide.tibetan.by_audience.items()},
                'by_period': {k: v.most_common(10) for k, v in self.guide.tibetan.by_period.items()},
                'notes': self.guide.tibetan.notes,
            },
            'sanskrit': {
                'primary_scheme': self.guide.sanskrit.primary_scheme,
                'total_terms_found': sum(self.guide.sanskrit.frequent_terms.values()),
                'unique_terms': len(self.guide.sanskrit.frequent_terms),
                'top_terms': Counter(self.guide.sanskrit.frequent_terms).most_common(30),
                'diacritics_used': dict(self.guide.sanskrit.diacritics_used),
                'by_audience': {k: v.most_common(10) for k, v in self.guide.sanskrit.by_audience.items()},
                'by_period': {k: v.most_common(10) for k, v in self.guide.sanskrit.by_period.items()},
                'notes': self.guide.sanskrit.notes,
            },
            'chinese': {
                'primary_scheme': self.guide.chinese.primary_scheme,
                'total_terms_found': sum(self.guide.chinese.frequent_terms.values()),
                'unique_terms': len(self.guide.chinese.frequent_terms),
                'top_terms': Counter(self.guide.chinese.frequent_terms).most_common(30),
                'diacritics_used': dict(self.guide.chinese.diacritics_used),
                'by_audience': {k: v.most_common(10) for k, v in self.guide.chinese.by_audience.items()},
                'by_period': {k: v.most_common(10) for k, v in self.guide.chinese.by_period.items()},
                'notes': self.guide.chinese.notes,
            },
            'burmese': {
                'primary_scheme': self.guide.burmese.primary_scheme,
                'total_terms_found': sum(self.guide.burmese.frequent_terms.values()),
                'unique_terms': len(self.guide.burmese.frequent_terms),
                'top_terms': Counter(self.guide.burmese.frequent_terms).most_common(30),
                'notes': self.guide.burmese.notes,
            },
            'recommendations': self._generate_recommendations(),
        }
        
        # Update summary
        for lang in ['tibetan', 'sanskrit', 'chinese', 'burmese']:
            if report[lang]['total_terms_found'] > 0:
                report['summary']['languages_found'].append(lang)
        
        return report
    
    def _generate_recommendations(self) -> list:
        """Generate style guide recommendations."""
        recommendations = []
        
        # Tibetan recommendations
        if self.guide.tibetan.frequent_terms:
            recommendations.append({
                'language': 'Tibetan',
                'scheme': 'Wylie transliteration',
                'conventions': [
                    "Use apostrophe (') for achung (འ)",
                    "Maintain syllable boundaries with spaces or periods",
                    "Preserve tsheg points as periods in technical contexts",
                ],
                'examples': [
                    ('bka\' \'gyur', 'Kangyur'),
                    ('bstan \'gyur', 'Tengyur'),
                    ('dge lugs', 'Geluk'),
                ],
            })
        
        # Sanskrit recommendations
        if self.guide.sanskrit.frequent_terms:
            recommendations.append({
                'language': 'Sanskrit',
                'scheme': 'IAST (International Alphabet of Sanskrit Transliteration)',
                'conventions': [
                    "Use full IAST diacritics in scholarly contexts",
                    "Maintain consistent use of retroflex markers (ṭ, ḍ, ṇ)",
                    "Use ṃ for anusvāra, ḥ for visarga",
                ],
                'examples': [
                    ('dharma', 'dharma (no diacritics needed)'),
                    ('saṃskṛta', 'Sanskrit (with retroflex ṛ)'),
                    ('śūnyatā', 'emptiness (with palatal ś)'),
                ],
            })
        
        # Chinese recommendations
        if self.guide.chinese.frequent_terms:
            tone_marks = bool(self.guide.chinese.diacritics_used)
            recommendations.append({
                'language': 'Chinese',
                'scheme': f"Pinyin {'with' if tone_marks else 'without'} tone marks",
                'conventions': [
                    "Use Hanyu Pinyin for Modern Standard Chinese",
                    f"{'Include' if tone_marks else 'Omit'} tone marks in running text",
                    "Capitalize proper nouns",
                ],
                'examples': [
                    ('Zhōngguó', 'China (with tones)') if tone_marks else ('Zhongguo', 'China'),
                    ('Hànyǔ', 'Chinese language') if tone_marks else ('Hanyu', 'Chinese language'),
                ],
            })
        
        # Burmese recommendations
        if self.guide.burmese.frequent_terms:
            recommendations.append({
                'language': 'Burmese',
                'scheme': 'MLC-based romanization',
                'conventions': [
                    "Use Myanmar Language Commission conventions as baseline",
                    "Mark tones where relevant for linguistic discussion",
                    "Use 'ky-' for palatal initials, not 'c-'",
                ],
            })
        
        return recommendations


def main():
    """Run transliteration analysis."""
    import sys
    
    corpus_path = Path("data/curated/all_documents.jsonl")
    if len(sys.argv) > 1:
        corpus_path = Path(sys.argv[1])
    
    print(f"Analyzing transliteration practices in: {corpus_path}")
    
    analyzer = TransliterationAnalyzer()
    guide = analyzer.analyze_corpus(corpus_path)
    report = analyzer.generate_report()
    
    # Save results
    output_dir = Path("style_profile")
    output_dir.mkdir(exist_ok=True)
    
    with open(output_dir / "transliteration_guide.json", 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    # Print summary
    print(f"\n{'='*60}")
    print("TRANSLITERATION STYLE GUIDE")
    print(f"{'='*60}")
    print(f"Documents analyzed: {report['summary']['documents_analyzed']}")
    print(f"Languages found: {', '.join(report['summary']['languages_found'])}")
    
    for lang in ['tibetan', 'sanskrit', 'chinese', 'burmese']:
        data = report[lang]
        if data['total_terms_found'] > 0:
            print(f"\n{lang.upper()}:")
            print(f"  Scheme: {data['primary_scheme']}")
            print(f"  Total terms found: {data['total_terms_found']:,}")
            print(f"  Unique terms: {data['unique_terms']}")
            if data['top_terms']:
                top5 = data['top_terms'][:5]
                print(f"  Top terms: {[t[0] for t in top5]}")
            if data.get('notes'):
                for note in data['notes'][:3]:
                    print(f"  Note: {note[:80]}...")
    
    print(f"\nRECOMMENDATIONS:")
    for rec in report.get('recommendations', []):
        print(f"\n  {rec['language']}:")
        print(f"    Scheme: {rec['scheme']}")
        for conv in rec.get('conventions', [])[:2]:
            print(f"    - {conv}")
    
    print(f"\nFull report saved to: {output_dir / 'transliteration_guide.json'}")


if __name__ == "__main__":
    main()

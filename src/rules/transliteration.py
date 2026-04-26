"""Transliteration consistency checking for Tibetan, Sanskrit, and other scripts."""

import re
import yaml
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Optional
from collections import defaultdict


@dataclass
class TransliterationFlag:
    """A flagged transliteration inconsistency."""
    text_span: str
    start: int
    end: int
    script: str
    issue_type: str  # 'inconsistency', 'scheme_mix', 'missing_original', 'encoding'
    severity: str
    explanation: str
    suggestion: str
    related_forms: list[str] = None


# Tibetan Wylie transliteration patterns
WYLIE_CONSONANTS = r"[kgncjtdnpbmtsdzwzhy'rl]"
WYLIE_VOWELS = r"[aeiou]"
WYLIE_SYLLABLE = r"[bmdg']*[kgncjtdnpbmtsdzwzhyrl]+[aeiou]?[gndmsbrl']*"

# Sanskrit IAST diacritics
IAST_CHARS = set("āīūṛṝḷḹṃḥśṣñṅṭḍṇ")
IAST_PATTERN = re.compile(r"[āīūṛṝḷḹṃḥśṣñṅṭḍṇ]")

# Common Tibetan terms and their expected forms
COMMON_TIBETAN_TERMS = {
    # Religious/philosophical terms
    "rdzogs chen": ["rdzogs-chen", "rdzogchen", "dzogchen"],
    "sangs rgyas": ["sangs-rgyas", "sangye"],
    "byang chub": ["byang-chub", "changchub"],
    "chos": ["chos"],
    "'phags pa": ["'phags-pa", "phagpa", "phags pa"],
    
    # Grammatical terms
    "byed pa": ["byed-pa"],
    "las": ["las"],
    "ba": ["ba", "pa"],
}


class TransliterationChecker:
    """Check transliteration consistency within documents."""
    
    def __init__(self, config_path: Optional[Path] = None):
        self.config = self._load_config(config_path)
        self.term_variants: dict[str, set[str]] = defaultdict(set)
    
    def _load_config(self, config_path: Optional[Path]) -> dict:
        """Load transliteration rules config."""
        default_config = {
            "tibetan": {"preferred_scheme": "wylie"},
            "sanskrit": {"preferred_scheme": "iast"},
        }
        
        if config_path and config_path.exists():
            with open(config_path) as f:
                return yaml.safe_load(f) or default_config
        
        return default_config
    
    def check_document(self, text: str) -> Iterator[TransliterationFlag]:
        """Check a document for transliteration issues."""
        # Reset term tracking for this document
        self.term_variants.clear()
        
        # Find potential transliterated terms
        yield from self._check_tibetan_consistency(text)
        yield from self._check_sanskrit_consistency(text)
        yield from self._check_scheme_mixing(text)
        yield from self._check_diacritic_issues(text)
    
    def _check_tibetan_consistency(self, text: str) -> Iterator[TransliterationFlag]:
        """Check Tibetan transliteration consistency."""
        # Pattern for Wylie-like sequences
        wylie_pattern = re.compile(
            r"\b([bmdg']*[kgncjtdnpbmtsdzwzhyrl]{1,4}[aeiou]?[gndmsbrl']*"
            r"(?:\s+[bmdg']*[kgncjtdnpbmtsdzwzhyrl]{1,4}[aeiou]?[gndmsbrl']*){0,3})\b",
            re.IGNORECASE
        )
        
        # Find potential Tibetan terms
        tibetan_candidates = []
        for match in wylie_pattern.finditer(text):
            term = match.group(1).lower()
            # Filter to likely Tibetan (has Wylie-specific features)
            if any(c in term for c in ["'", "ng", "ts", "dz", "zh"]) or \
               re.search(r"[bmdg][kgncjtdnpbmtsdzwzhyrl]", term):
                tibetan_candidates.append((term, match.start(), match.end()))
        
        # Check for hyphenation inconsistency
        hyphenated = set()
        non_hyphenated = set()
        
        for term, start, end in tibetan_candidates:
            if "-" in term:
                base = term.replace("-", " ")
                hyphenated.add(base)
            else:
                non_hyphenated.add(term)
        
        # Flag inconsistencies
        inconsistent = hyphenated & non_hyphenated
        for term in inconsistent:
            yield TransliterationFlag(
                text_span=term,
                start=0,  # Would need to track positions
                end=0,
                script="tibetan",
                issue_type="inconsistency",
                severity="medium",
                explanation=f"Term '{term}' appears both hyphenated and non-hyphenated",
                suggestion="Choose one style and apply consistently",
                related_forms=list(hyphenated | non_hyphenated)
            )
        
        # Check for achung consistency (' vs ')
        achung_straight = re.findall(r"'[a-z]", text)
        achung_curly = re.findall(r"'[a-z]", text)
        
        if achung_straight and achung_curly:
            yield TransliterationFlag(
                text_span="' vs '",
                start=0,
                end=0,
                script="tibetan",
                issue_type="inconsistency",
                severity="low",
                explanation="Mixed use of straight apostrophe (') and curly apostrophe (') for Tibetan achung",
                suggestion="Use straight apostrophe (') consistently for Wylie transliteration",
            )
    
    def _check_sanskrit_consistency(self, text: str) -> Iterator[TransliterationFlag]:
        """Check Sanskrit IAST transliteration consistency."""
        # Find words with IAST diacritics
        iast_words = set()
        non_iast_words = set()
        
        # Common Sanskrit terms that should have diacritics
        sanskrit_terms = {
            "dharma": "dharma",
            "karma": "karma", 
            "buddha": "buddha",
            "sutra": "sūtra",
            "mantra": "mantra",
            "tantra": "tantra",
            "nirvana": "nirvāṇa",
            "samsara": "saṃsāra",
            "prajna": "prajñā",
        }
        
        text_lower = text.lower()
        
        for plain, iast in sanskrit_terms.items():
            if plain in text_lower:
                has_iast = any(c in text for c in IAST_CHARS)
                
                # Check if this specific term appears with diacritics elsewhere
                if iast != plain and iast in text_lower:
                    if plain in text_lower:
                        yield TransliterationFlag(
                            text_span=plain,
                            start=text_lower.find(plain),
                            end=text_lower.find(plain) + len(plain),
                            script="sanskrit",
                            issue_type="inconsistency",
                            severity="medium",
                            explanation=f"Term appears both as '{plain}' and '{iast}'",
                            suggestion=f"Use IAST form '{iast}' consistently",
                            related_forms=[plain, iast]
                        )
    
    def _check_scheme_mixing(self, text: str) -> Iterator[TransliterationFlag]:
        """Check for mixing of transliteration schemes."""
        # Detect THL extended Wylie vs basic Wylie
        # THL uses 'a for achung, basic might use ḥ
        
        # Check for phonetic vs transliteration mixing
        phonetic_markers = ["ch'", "ts'", "zh", "sh"]  # Aspirated phonetic
        wylie_markers = ["tsh", "ch", "zh", "sh"]       # Could be either
        
        # Check for Pinyin mixed with Wylie (common error)
        pinyin_patterns = [
            (r"\bqi\b", "Pinyin 'qi' - should this be Tibetan?"),
            (r"\bxi\b", "Pinyin 'xi' - should this be Tibetan?"),
            (r"\bzhi\b", "Pinyin 'zhi' mixed with Wylie?"),
        ]
        
        for pattern, explanation in pinyin_patterns:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                # Check context - is this near Tibetan terms?
                context_start = max(0, match.start() - 50)
                context_end = min(len(text), match.end() + 50)
                context = text[context_start:context_end]
                
                # Only flag if context suggests Tibetan discussion
                if any(t in context.lower() for t in ["tibetan", "wylie", "bod", "lha"]):
                    yield TransliterationFlag(
                        text_span=match.group(0),
                        start=match.start(),
                        end=match.end(),
                        script="mixed",
                        issue_type="scheme_mix",
                        severity="low",
                        explanation=explanation,
                        suggestion="Verify this is the intended transliteration scheme",
                    )
    
    def _check_diacritic_issues(self, text: str) -> Iterator[TransliterationFlag]:
        """Check for diacritic encoding issues."""
        # Look for common encoding problems
        encoding_issues = [
            # Decomposed vs precomposed
            (r"a\u0304", "ā", "Decomposed ā - should be precomposed"),
            (r"i\u0304", "ī", "Decomposed ī - should be precomposed"),
            (r"u\u0304", "ū", "Decomposed ū - should be precomposed"),
            (r"n\u0303", "ñ", "Decomposed ñ - should be precomposed"),
            (r"s\u0323", "ṣ", "Decomposed ṣ - should be precomposed"),
            
            # Common corruption patterns
            (r"Ä", None, "Possible encoding corruption"),
            (r"Ã", None, "Possible encoding corruption"),
            (r"â€", None, "UTF-8 encoding displayed as Latin-1"),
        ]
        
        for pattern, replacement, explanation in encoding_issues:
            for match in re.finditer(pattern, text):
                suggestion = f"Replace with '{replacement}'" if replacement else "Check source encoding"
                yield TransliterationFlag(
                    text_span=match.group(0),
                    start=match.start(),
                    end=match.end(),
                    script="encoding",
                    issue_type="encoding",
                    severity="high" if replacement is None else "medium",
                    explanation=explanation,
                    suggestion=suggestion,
                )


def check_transliteration(text: str, config_path: Optional[str] = None) -> list[TransliterationFlag]:
    """Convenience function to check transliteration in text."""
    config = Path(config_path) if config_path else None
    checker = TransliterationChecker(config)
    return list(checker.check_document(text))


def check_corpus_transliteration(
    processed_dir: str,
    output_path: str = "style_profile/transliteration_report.json"
) -> dict:
    """Check transliteration consistency across corpus."""
    import json
    from pathlib import Path
    
    processed_dir = Path(processed_dir)
    checker = TransliterationChecker()
    
    # Load texts
    texts_path = processed_dir / "texts.jsonl"
    if not texts_path.exists():
        return {"error": "texts.jsonl not found"}
    
    all_issues = []
    doc_counts = defaultdict(int)
    
    with open(texts_path, encoding="utf-8") as f:
        for line in f:
            doc = json.loads(line)
            issues = list(checker.check_document(doc["text"]))
            
            for issue in issues:
                all_issues.append({
                    "doc_id": doc["doc_id"],
                    "path": doc["path"],
                    **{k: v for k, v in issue.__dict__.items() if v is not None}
                })
                doc_counts[issue.issue_type] += 1
    
    result = {
        "total_issues": len(all_issues),
        "by_type": dict(doc_counts),
        "issues": all_issues[:100],  # Limit output
    }
    
    with open(output_path, "w") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    return result

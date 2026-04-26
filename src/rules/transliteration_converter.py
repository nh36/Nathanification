"""
Transliteration Converter

Converts between:
1. Standard Wylie transliteration
2. Nathan Hill's 2019 book phonemic notation
3. Extended Wylie (with IAST diacritics)

Based on conventions documented in "Historical Phonology of Old Tibetan" (2019).
"""

import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class ConversionResult:
    """Result of a transliteration conversion."""
    original: str
    converted: str
    scheme_from: str
    scheme_to: str
    changes: list[tuple[str, str, int]]  # (original, replacement, position)


class TibetanTransliterationConverter:
    """Convert between Tibetan transliteration schemes."""
    
    # Wylie → 2019 Phonemic mappings
    # Order matters: longer sequences first
    WYLIE_TO_PHONEMIC = [
        # Digraphs and trigraphs first
        ('tsh', 'tsh'),   # Keep as is
        ('dzh', 'dźh'),   # If exists
        ('ng', 'ṅ'),      # Velar nasal
        ('ny', 'ñ'),      # Palatal nasal
        ('sh', 'ś'),      # Palatal fricative
        ('zh', 'ź'),      # Voiced palatal fricative
        # hr and lh are kept as-is (not converted to r̥/l̥)
        ('ch', 'čh'),     # Aspirated palatal
        # Single characters
        ('c', 'č'),       # Palatal affricate
        ('j', 'ǰ'),       # Voiced palatal affricate
        # A-chung: context-dependent
        # In syllable-final position or as prefix, represents [ɣ]
    ]
    
    # 2019 Phonemic → Wylie mappings (reverse)
    PHONEMIC_TO_WYLIE = [
        ('tsh', 'tsh'),
        ('čh', 'ch'),
        ('ṅ', 'ng'),
        ('ñ', 'ny'),
        ('ś', 'sh'),
        ('ź', 'zh'),
        # hr and lh stay as-is (no r̥/l̥ conversions)
        ('č', 'c'),
        ('ǰ', 'j'),
        ('ḫ', "'"),       # A-chung
    ]
    
    # A-chung patterns in Wylie
    # These indicate phonetic [ɣ] and should become ḫ in phonemic
    ACHUNG_PATTERNS = [
        r"'([kg])",       # 'k, 'g prefixes
        r"'([ptdnbm])",   # Other prefixed consonants  
        r"'([aeiou])",    # Before vowels
        r"([aeiou])'",    # After vowels (syllable-final)
        r"'$",            # End of syllable
    ]
    
    def __init__(self):
        # Compile regex patterns
        self._wylie_pattern = self._build_pattern(self.WYLIE_TO_PHONEMIC)
        self._phonemic_pattern = self._build_pattern(self.PHONEMIC_TO_WYLIE)
    
    def _build_pattern(self, mappings: list[tuple[str, str]]) -> re.Pattern:
        """Build regex pattern from mappings."""
        # Escape special chars and sort by length (longest first)
        patterns = sorted([re.escape(m[0]) for m in mappings], key=len, reverse=True)
        return re.compile('|'.join(patterns), re.IGNORECASE)
    
    def wylie_to_phonemic(self, text: str, convert_achung: bool = True) -> ConversionResult:
        """
        Convert Wylie transliteration to 2019 phonemic notation.
        
        Args:
            text: Wylie transliterated text
            convert_achung: If True, convert ' to ḫ in appropriate contexts
        
        Returns:
            ConversionResult with converted text and change log
        """
        changes = []
        result = text
        
        # Apply mappings
        for wylie, phonemic in self.WYLIE_TO_PHONEMIC:
            if wylie in result.lower():
                # Find all occurrences (case-preserving)
                pattern = re.compile(re.escape(wylie), re.IGNORECASE)
                for match in pattern.finditer(result):
                    pos = match.start()
                    original = match.group()
                    # Preserve case of first letter
                    if original[0].isupper() and phonemic[0].isalpha():
                        replacement = phonemic[0].upper() + phonemic[1:]
                    else:
                        replacement = phonemic
                    changes.append((original, replacement, pos))
                
                # Replace
                result = pattern.sub(
                    lambda m: phonemic[0].upper() + phonemic[1:] if m.group()[0].isupper() else phonemic,
                    result
                )
        
        # Handle a-chung (') → ḫ
        if convert_achung:
            result, achung_changes = self._convert_achung_to_phonemic(result)
            changes.extend(achung_changes)
        
        return ConversionResult(
            original=text,
            converted=result,
            scheme_from='wylie',
            scheme_to='phonemic_2019',
            changes=changes
        )
    
    def phonemic_to_wylie(self, text: str) -> ConversionResult:
        """
        Convert 2019 phonemic notation to Wylie transliteration.
        
        Args:
            text: Phonemic notation text
        
        Returns:
            ConversionResult with converted text and change log
        """
        changes = []
        result = text
        
        # Apply mappings - longer patterns first for proper replacement
        # Sort by length to ensure čh is replaced before č
        sorted_mappings = sorted(self.PHONEMIC_TO_WYLIE, key=lambda x: len(x[0]), reverse=True)
        
        for phonemic, wylie in sorted_mappings:
            if phonemic in result:
                # Find all occurrences
                pattern = re.compile(re.escape(phonemic), re.IGNORECASE)
                for match in pattern.finditer(result):
                    pos = match.start()
                    original = match.group()
                    if original[0].isupper() and wylie[0].isalpha():
                        replacement = wylie[0].upper() + wylie[1:]
                    else:
                        replacement = wylie
                    changes.append((original, replacement, pos))
                
                result = pattern.sub(
                    lambda m: wylie[0].upper() + wylie[1:] if m.group()[0].isupper() and wylie[0].isalpha() else wylie,
                    result
                )
        
        return ConversionResult(
            original=text,
            converted=result,
            scheme_from='phonemic_2019',
            scheme_to='wylie',
            changes=changes
        )
    
    def _convert_achung_to_phonemic(self, text: str) -> tuple[str, list]:
        """Convert a-chung (') to ḫ in phonemic contexts."""
        changes = []
        result = text
        
        # Pattern: ' followed by consonant or vowel (prefix/superscript position)
        # Or ' at syllable boundaries
        
        # Simple approach: replace all ' with ḫ
        # More sophisticated would analyze syllable structure
        
        for match in re.finditer(r"'", result):
            pos = match.start()
            changes.append(("'", "ḫ", pos))
        
        result = result.replace("'", "ḫ")
        
        return result, changes
    
    def detect_scheme(self, text: str) -> str:
        """
        Detect which transliteration scheme is being used.
        
        Returns: 'wylie', 'phonemic_2019', 'mixed', or 'unknown'
        """
        # Phonemic indicators
        phonemic_chars = set('ṅñśźčǰḫr̥l̥')
        has_phonemic = any(c in text for c in phonemic_chars)
        
        # Wylie indicators
        wylie_patterns = ['ng', 'ny', 'sh', 'zh', 'ch', "'"]
        has_wylie = any(p in text.lower() for p in wylie_patterns)
        
        if has_phonemic and has_wylie:
            return 'mixed'
        elif has_phonemic:
            return 'phonemic_2019'
        elif has_wylie:
            return 'wylie'
        else:
            return 'unknown'
    
    def normalize(self, text: str, target: str = 'wylie') -> ConversionResult:
        """
        Normalize text to a target scheme, auto-detecting the source.
        
        Args:
            text: Input text
            target: 'wylie' or 'phonemic_2019'
        
        Returns:
            ConversionResult
        """
        source = self.detect_scheme(text)
        
        if source == target:
            return ConversionResult(
                original=text,
                converted=text,
                scheme_from=source,
                scheme_to=target,
                changes=[]
            )
        
        if target == 'wylie':
            return self.phonemic_to_wylie(text)
        else:
            return self.wylie_to_phonemic(text)


class SanskritTransliterationConverter:
    """Convert between Sanskrit transliteration schemes."""
    
    # Harvard-Kyoto → IAST
    HK_TO_IAST = [
        ('AA', 'ā'), ('II', 'ī'), ('UU', 'ū'),
        ('RR', 'ṝ'), ('LL', 'ḹ'),
        ('R', 'ṛ'), ('L', 'ḷ'),
        ('M', 'ṃ'), ('H', 'ḥ'),
        ('G', 'ṅ'), ('J', 'ñ'),
        ('T', 'ṭ'), ('D', 'ḍ'), ('N', 'ṇ'),
        ('z', 'ś'), ('S', 'ṣ'),
        ('aa', 'ā'), ('ii', 'ī'), ('uu', 'ū'),
    ]
    
    # IAST → Harvard-Kyoto
    IAST_TO_HK = [(iast, hk) for hk, iast in HK_TO_IAST]
    
    def iast_to_hk(self, text: str) -> str:
        """Convert IAST to Harvard-Kyoto."""
        result = text
        for iast, hk in self.IAST_TO_HK:
            result = result.replace(iast, hk)
        return result
    
    def hk_to_iast(self, text: str) -> str:
        """Convert Harvard-Kyoto to IAST."""
        result = text
        for hk, iast in self.HK_TO_IAST:
            result = result.replace(hk, iast)
        return result


class ChineseTransliterationConverter:
    """Convert between Chinese romanization schemes."""
    
    # Pinyin tone marks → tone numbers
    TONE_MARKS = {
        'ā': ('a', '1'), 'á': ('a', '2'), 'ǎ': ('a', '3'), 'à': ('a', '4'),
        'ē': ('e', '1'), 'é': ('e', '2'), 'ě': ('e', '3'), 'è': ('e', '4'),
        'ī': ('i', '1'), 'í': ('i', '2'), 'ǐ': ('i', '3'), 'ì': ('i', '4'),
        'ō': ('o', '1'), 'ó': ('o', '2'), 'ǒ': ('o', '3'), 'ò': ('o', '4'),
        'ū': ('u', '1'), 'ú': ('u', '2'), 'ǔ': ('u', '3'), 'ù': ('u', '4'),
        'ǖ': ('ü', '1'), 'ǘ': ('ü', '2'), 'ǚ': ('ü', '3'), 'ǜ': ('ü', '4'),
    }
    
    def pinyin_marks_to_numbers(self, text: str) -> str:
        """Convert tone marks to tone numbers (e.g., mā → ma1)."""
        result = list(text)
        tone = None
        
        for i, char in enumerate(result):
            if char in self.TONE_MARKS:
                base, tone_num = self.TONE_MARKS[char]
                result[i] = base
                tone = (i, tone_num)
        
        # Insert tone number at end of syllable (simplified)
        if tone:
            pos, num = tone
            # Find syllable end
            result.insert(pos + 1, num)
        
        return ''.join(result)
    
    def pinyin_numbers_to_marks(self, text: str) -> str:
        """Convert tone numbers to tone marks (e.g., ma1 → mā)."""
        # This is more complex - need to identify syllables
        # Simplified version: just handle common patterns
        
        tone_map = {
            'a1': 'ā', 'a2': 'á', 'a3': 'ǎ', 'a4': 'à',
            'e1': 'ē', 'e2': 'é', 'e3': 'ě', 'e4': 'è',
            'i1': 'ī', 'i2': 'í', 'i3': 'ǐ', 'i4': 'ì',
            'o1': 'ō', 'o2': 'ó', 'o3': 'ǒ', 'o4': 'ò',
            'u1': 'ū', 'u2': 'ú', 'u3': 'ǔ', 'u4': 'ù',
        }
        
        result = text
        for pattern, replacement in tone_map.items():
            result = result.replace(pattern, replacement)
        
        return result


class UnifiedConverter:
    """Unified converter for all supported languages."""
    
    def __init__(self):
        self.tibetan = TibetanTransliterationConverter()
        self.sanskrit = SanskritTransliterationConverter()
        self.chinese = ChineseTransliterationConverter()
    
    def convert(self, text: str, language: str, 
                source_scheme: str, target_scheme: str) -> ConversionResult:
        """
        Convert text between transliteration schemes.
        
        Args:
            text: Input text
            language: 'tibetan', 'sanskrit', or 'chinese'
            source_scheme: Source scheme name
            target_scheme: Target scheme name
        
        Returns:
            ConversionResult
        """
        if language == 'tibetan':
            if source_scheme == 'wylie' and target_scheme in ('phonemic', 'phonemic_2019'):
                return self.tibetan.wylie_to_phonemic(text)
            elif source_scheme in ('phonemic', 'phonemic_2019') and target_scheme == 'wylie':
                return self.tibetan.phonemic_to_wylie(text)
        
        elif language == 'sanskrit':
            if source_scheme == 'hk' and target_scheme == 'iast':
                converted = self.sanskrit.hk_to_iast(text)
            elif source_scheme == 'iast' and target_scheme == 'hk':
                converted = self.sanskrit.iast_to_hk(text)
            else:
                converted = text
            
            return ConversionResult(
                original=text,
                converted=converted,
                scheme_from=source_scheme,
                scheme_to=target_scheme,
                changes=[]
            )
        
        elif language == 'chinese':
            if 'number' in target_scheme:
                converted = self.chinese.pinyin_marks_to_numbers(text)
            elif 'mark' in target_scheme:
                converted = self.chinese.pinyin_numbers_to_marks(text)
            else:
                converted = text
            
            return ConversionResult(
                original=text,
                converted=converted,
                scheme_from=source_scheme,
                scheme_to=target_scheme,
                changes=[]
            )
        
        # Fallback
        return ConversionResult(
            original=text,
            converted=text,
            scheme_from=source_scheme,
            scheme_to=target_scheme,
            changes=[]
        )


def main():
    """Demo the converter."""
    converter = TibetanTransliterationConverter()
    
    print("=" * 60)
    print("TIBETAN TRANSLITERATION CONVERTER")
    print("=" * 60)
    
    # Test cases: Wylie → Phonemic
    wylie_examples = [
        "bka' 'gyur",
        "dbu ma",
        "rje btsun",
        "bzhin",
        "gzhan",
        "'phags pa",
        "byang chub sems dpa'",
        "chos",
        "lhag pa",
        "nyin zhag",
    ]
    
    print("\nWYLIE → PHONEMIC (2019 Book):")
    print("-" * 40)
    for wylie in wylie_examples:
        result = converter.wylie_to_phonemic(wylie)
        print(f"  {wylie:25} → {result.converted}")
    
    # Test cases: Phonemic → Wylie
    phonemic_examples = [
        "bkaḫ ḫgyur",
        "dbu ma",
        "rǰe btsun",
        "bźin",
        "gźan",
        "ḫpḫags pa",
        "byaṅ čub sems dpaḫ",
        "čos",
        "l̥ag pa",
        "ñin źag",
    ]
    
    print("\nPHONEMIC (2019) → WYLIE:")
    print("-" * 40)
    for phonemic in phonemic_examples:
        result = converter.phonemic_to_wylie(phonemic)
        print(f"  {phonemic:25} → {result.converted}")
    
    # Scheme detection
    print("\nSCHEME DETECTION:")
    print("-" * 40)
    test_texts = [
        "bka' 'gyur bstan 'gyur",
        "bkaḫ ḫgyur bstan ḫgyur",
        "ṅa ñi ś",
        "ng ny sh",
    ]
    for text in test_texts:
        scheme = converter.detect_scheme(text)
        print(f"  '{text[:30]}' → {scheme}")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()

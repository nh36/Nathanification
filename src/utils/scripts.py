"""Script detection and Unicode analysis utilities."""

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from typing import Iterator


@dataclass
class ScriptSpan:
    """A span of text in a particular script."""
    script: str
    text: str
    start: int
    end: int


# Unicode block ranges for scripts Nathan uses
SCRIPT_RANGES = {
    "tibetan": (0x0F00, 0x0FFF),
    "chinese": [
        (0x4E00, 0x9FFF),    # CJK Unified Ideographs
        (0x3400, 0x4DBF),    # CJK Extension A
        (0x20000, 0x2A6DF), # CJK Extension B
        (0xF900, 0xFAFF),   # CJK Compatibility Ideographs
    ],
    "devanagari": (0x0900, 0x097F),
    "burmese": (0x1000, 0x109F),
    "greek": (0x0370, 0x03FF),
    "cyrillic": (0x0400, 0x04FF),
    "phags_pa": (0xA840, 0xA87F),
    "arabic": (0x0600, 0x06FF),
    "hebrew": (0x0590, 0x05FF),
    "thai": (0x0E00, 0x0E7F),
    "khmer": (0x1780, 0x17FF),
    "mongolian": (0x1800, 0x18AF),
}


def get_script(char: str) -> str:
    """Determine the script of a single character."""
    if not char:
        return "unknown"
    
    cp = ord(char)
    
    # Check Latin first (most common)
    if (0x0041 <= cp <= 0x007A) or (0x00C0 <= cp <= 0x024F):
        return "latin"
    
    # Check common punctuation and whitespace
    if char.isspace():
        return "whitespace"
    if unicodedata.category(char).startswith("P"):
        return "punctuation"
    if unicodedata.category(char).startswith("N"):
        return "numeric"
    
    # Check script ranges
    for script, ranges in SCRIPT_RANGES.items():
        if isinstance(ranges, tuple):
            ranges = [ranges]
        for start, end in ranges:
            if start <= cp <= end:
                return script
    
    # Try Unicode script property
    try:
        name = unicodedata.name(char, "")
        if "TIBETAN" in name:
            return "tibetan"
        if "CJK" in name or "CHINESE" in name:
            return "chinese"
        if "DEVANAGARI" in name:
            return "devanagari"
        if "MYANMAR" in name or "BURMESE" in name:
            return "burmese"
        if "GREEK" in name:
            return "greek"
    except ValueError:
        pass
    
    return "other"


def detect_scripts(text: str) -> dict[str, int]:
    """Count characters by script in a text.
    
    Returns:
        Dictionary mapping script names to character counts
    """
    counter = Counter()
    for char in text:
        script = get_script(char)
        if script not in ("whitespace", "punctuation", "numeric"):
            counter[script] += 1
    return dict(counter)


def script_spans(text: str) -> Iterator[ScriptSpan]:
    """Yield contiguous spans of text in the same script.
    
    Punctuation and whitespace are grouped with adjacent script text.
    """
    if not text:
        return
    
    current_script = None
    current_start = 0
    current_text = []
    
    for i, char in enumerate(text):
        script = get_script(char)
        
        # Group punctuation/whitespace with current script
        if script in ("whitespace", "punctuation", "numeric"):
            current_text.append(char)
            continue
        
        if script != current_script:
            # Yield previous span
            if current_text and current_script:
                yield ScriptSpan(
                    script=current_script,
                    text="".join(current_text),
                    start=current_start,
                    end=i
                )
            current_script = script
            current_start = i
            current_text = [char]
        else:
            current_text.append(char)
    
    # Yield final span
    if current_text and current_script:
        yield ScriptSpan(
            script=current_script,
            text="".join(current_text),
            start=current_start,
            end=len(text)
        )


def has_non_latin_scripts(text: str) -> bool:
    """Check if text contains any non-Latin scripts."""
    scripts = detect_scripts(text)
    return any(s != "latin" and s != "other" for s in scripts)


def script_distribution(text: str) -> dict[str, float]:
    """Calculate script distribution as percentages.
    
    Returns:
        Dictionary mapping script names to percentage of total
    """
    counts = detect_scripts(text)
    total = sum(counts.values())
    if total == 0:
        return {}
    return {script: count / total for script, count in counts.items()}


def is_tibetan_wylie(text: str) -> bool:
    """Check if text looks like Wylie transliteration of Tibetan.
    
    Wylie uses specific letter combinations and markers.
    """
    wylie_markers = [
        r"b[srklt]",  # consonant clusters
        r"[gmdn]'",   # with achung
        r"'[pbmdngw]", # achung prefix
        r"[aeiouy]",  # vowels
    ]
    wylie_pattern = "|".join(wylie_markers)
    
    # Check for Wylie-like patterns in Latin text
    scripts = detect_scripts(text)
    if scripts.get("latin", 0) < len(text) * 0.5:
        return False
    
    matches = len(re.findall(wylie_pattern, text.lower()))
    return matches > len(text) * 0.1


def normalize_unicode(text: str, form: str = "NFC") -> str:
    """Normalize Unicode text to specified form.
    
    Args:
        text: Input text
        form: Normalization form (NFC, NFD, NFKC, NFKD)
        
    Returns:
        Normalized text
    """
    return unicodedata.normalize(form, text)


def find_combining_sequences(text: str) -> list[tuple[int, str]]:
    """Find positions where combining characters are used.
    
    These may indicate unstable character sequences that should
    be precomposed where possible.
    """
    results = []
    for i, char in enumerate(text):
        if unicodedata.combining(char):
            # Get the base character and combining sequence
            start = max(0, i - 1)
            end = i + 1
            while end < len(text) and unicodedata.combining(text[end]):
                end += 1
            results.append((start, text[start:end]))
    return results

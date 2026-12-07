"""Candidate prose diagnostics, not an authorial score or a rejection rule."""

import re
from collections import Counter
from dataclasses import asdict

from ..rules.rhetorical_negation import detect_rhetorical_negation
from .document import PANDOC_RAW, note_anchors

_APPARATUS = re.compile(r"^(?:\s*(?:<!--.*?-->|\|.*|\[\^[^\]]+\]:.*)\s*)$", re.MULTILINE)
_ABBREVIATION = re.compile(r"\b(?:e\.g|i\.e|cf|pp?|s\.v|n|vol|fig|no)\.", re.IGNORECASE)
_SENTENCE_END = re.compile(r"""(?:[.!?][’”"')]*)(?=\s+(?:[‘“"'(*\\]*[A-Z]))|[.!?]\s*$""")


def prose_only(text: str) -> str:
    """Exclude apparatus punctuation without erasing linguistic subjects."""
    text = _APPARATUS.sub("", text)

    def replace(match):
        value = match[0]
        if value.startswith(("[", "http")) or (
            value.startswith("(") and re.search(r"\b\d{4}\b", value)
        ):
            return "x"
        if value.startswith("\\") and "{" in value:
            return value.partition("{")[2][:-1].replace(".", "")
        return value.replace(".", "").replace(":", "").replace(";", "")

    return PANDOC_RAW.sub(replace, text)


def style_diagnostics(text: str) -> dict:
    prose = prose_only(text)
    prose = _ABBREVIATION.sub(lambda match: match[0].replace(".", ""), prose)
    sentences = [p.strip() for p in _SENTENCE_END.split(prose) if p.strip()]
    words = [len(re.findall(r"\b\w+(?:[’'-]\w+)*\b", sentence)) for sentence in sentences]
    return {
        "rhetorical_negation": [
            asdict(flag) for flag in detect_rhetorical_negation(prose_only(text))
        ],
        "colon_count": prose.count(":"),
        "semicolon_count": prose.count(";"),
        "question_count": prose.count("?"),
        "sentence_word_counts": words,
        "possible_density": [
            {"words": count, "text": sentence} for sentence, count in zip(sentences, words)
            if count >= 42 or sentence.count(";") >= 2
        ],
    }


def section_protection(original: str, revision: str) -> list[str]:
    """Guard natural-prose section proposals without fixing paragraph count."""
    failures = []
    if not revision.strip() or re.search(r"(?m)^\s*(?:#|```|~~~|<!--|\|)", revision):
        failures.append("Expected prose paragraphs, with no new headings or displays.")
    if Counter(PANDOC_RAW.findall(original)) != Counter(PANDOC_RAW.findall(revision)):
        failures.append("Protected text was added, removed, or changed.")
    if note_anchors(original, PANDOC_RAW) != note_anchors(revision, PANDOC_RAW):
        failures.append("A note callout moved away from its protected anchor.")
    return failures

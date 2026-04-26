"""Detect rhetorical negation: 'not X, but Y' and related contrastive
constructions where the negative half is rhetorical filler rather than
informative.

Common AI-generated tells include:
  - "not a sterile comparison ..., but a fresh look"
  - "not only X but also Y"
  - "not just X but Y"
  - "not so much X as Y"
  - "X rather than Y"            (contrastive, often padding)
  - "X, not Y"                   (post-positioned negation)

The positive formulation alone is usually stronger.
"""

import re
from dataclasses import dataclass
from typing import Iterator


@dataclass
class RhetoricalNegationFlag:
    """A detected rhetorical-negation construction."""
    text: str
    start: int
    end: int
    pattern_name: str
    severity: str  # 'low' or 'medium'
    suggestion: str


# Each pattern is (regex, name, severity, suggestion). Patterns are
# case-insensitive and operate on raw text. We bound the X span to keep
# matches local and avoid runaway matching across paragraphs.

_X = r"[^.\n;:]{1,120}?"   # X: up to 120 non-terminal chars, non-greedy

_PATTERNS: list[tuple[re.Pattern, str, str, str]] = [
    # ---- specific patterns first so they win the dedup race ----
    # "not only X but (also) Y"
    (
        re.compile(rf"\bnot\s+only\s+{_X}\s+but\s+(?:also\s+)?\w",
                   re.IGNORECASE),
        "not_only_X_but_Y",
        "medium",
        "'Not only … but also' is often padding. Consider just stating Y, or coordinating with 'and'.",
    ),
    # "not just X but Y"
    (
        re.compile(rf"\bnot\s+just\s+{_X}\s+but\s+(?:also\s+)?\w",
                   re.IGNORECASE),
        "not_just_X_but_Y",
        "medium",
        "'Not just … but' is often padding. Consider just stating Y.",
    ),
    # "not merely X but Y"
    (
        re.compile(rf"\bnot\s+merely\s+{_X}\s+but\s+(?:also\s+)?\w",
                   re.IGNORECASE),
        "not_merely_X_but_Y",
        "medium",
        "'Not merely … but' is often padding. Consider just stating Y.",
    ),
    # "not simply X but Y"
    (
        re.compile(rf"\bnot\s+simply\s+{_X}\s+but\s+(?:also\s+)?\w",
                   re.IGNORECASE),
        "not_simply_X_but_Y",
        "medium",
        "'Not simply … but' is often padding. Consider just stating Y.",
    ),
    # "not so much X as Y"
    (
        re.compile(rf"\bnot\s+so\s+much\s+{_X}\s+as\s+\w",
                   re.IGNORECASE),
        "not_so_much_X_as_Y",
        "medium",
        "'Not so much … as' is rhetorical contrast. Consider just stating the positive claim.",
    ),
    # ---- general "not X but Y" — must NOT match the specific cases above ----
    (
        re.compile(
            rf"\bnot\s+(?!only\b|just\b|merely\b|simply\b|so\s+much\b)"
            rf"{_X}[,;]?\s+but\s+(?:rather\s+|instead\s+)?\w",
            re.IGNORECASE,
        ),
        "not_X_but_Y",
        "medium",
        "Rhetorical negation. The positive ('but') half is usually stronger on its own.",
    ),
    # "X rather than Y"  (verb/noun contrast — often padding)
    (
        re.compile(r"\b\w+\s+rather\s+than\s+\w+", re.IGNORECASE),
        "X_rather_than_Y",
        "low",
        "Contrastive 'rather than' may be unneeded. Consider whether the positive alone is stronger.",
    ),
    # "X, not Y" — post-positioned negation, e.g. "a fresh look, not a sterile comparison"
    (
        re.compile(rf"\b\w+\s*,\s+not\s+(?:a\s+|an\s+|the\s+)?\w+",
                   re.IGNORECASE),
        "X_not_Y",
        "low",
        "Post-positioned negation. Consider whether the positive alone is stronger.",
    ),
]


def detect_rhetorical_negation(text: str) -> Iterator[RhetoricalNegationFlag]:
    """Yield rhetorical-negation flags found in `text`.

    Overlapping matches from different patterns are all yielded; the
    engine sorts and de-duplicates by position downstream if needed.
    """
    seen: set[tuple[int, int]] = set()
    for regex, name, severity, suggestion in _PATTERNS:
        for m in regex.finditer(text):
            key = (m.start(), m.end())
            if key in seen:
                continue
            seen.add(key)
            yield RhetoricalNegationFlag(
                text=m.group(0),
                start=m.start(),
                end=m.end(),
                pattern_name=name,
                severity=severity,
                suggestion=suggestion,
            )


def rhetorical_negation_density(text: str) -> float:
    """Return rhetorical-negation hits per 100 words."""
    words = max(len(text.split()), 1)
    n = sum(1 for _ in detect_rhetorical_negation(text))
    return 100.0 * n / words

"""Detection of academic clichés and AI-generated prose markers."""

import re
import yaml
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Optional


@dataclass
class ClicheFlag:
    """A flagged cliché or dispreferred phrase."""
    pattern: str
    matched_text: str
    start: int
    end: int
    category: str
    severity: str  # 'low', 'medium', 'high'
    suggestion: str


# Default AI markers if config not available
DEFAULT_AI_MARKERS = [
    ("delve into", "high", "Use 'examine', 'analyze', or 'investigate'"),
    ("delves into", "high", "Use 'examines', 'analyzes', or 'investigates'"),
    ("it's important to", "medium", "State directly without preamble"),
    ("it's worth noting", "medium", "State directly"),
    ("crucial role", "medium", "Be specific about the role"),
    ("play a crucial role", "high", "Be specific about the contribution"),
    ("rich tapestry", "high", "Delete metaphor; be concrete"),
    ("a testament to", "medium", "Be direct about the evidence"),
    ("pave the way", "medium", "Be specific about the contribution"),
    ("at the heart of", "medium", "Use 'central to' or be more specific"),
    ("dive deep", "high", "Use 'examine closely' or 'analyze'"),
    ("leverage", "medium", "Use 'use', 'employ', or be specific"),
    ("utilize", "low", "Use 'use'"),
    ("impactful", "medium", "Be specific about the effect"),
    ("navigate the complexities", "high", "Be specific about the difficulty"),
    ("shed light on", "medium", "Use 'clarify', 'explain', or 'illuminate'"),
    ("take a closer look", "medium", "Use 'examine' or 'analyze'"),
    ("embark on", "medium", "Use 'begin' or 'undertake'"),
    ("in today's world", "high", "Delete or be specific"),
    ("in this day and age", "high", "Delete or be specific"),
]

DEFAULT_ACADEMIC_PADDING = [
    ("it is important to note that", "medium", "Delete or state directly"),
    ("it should be noted that", "medium", "Delete and state directly"),
    ("it is worth mentioning that", "low", "State directly"),
    ("it goes without saying", "high", "Delete entirely"),
    ("needless to say", "high", "Delete entirely"),
    ("as we all know", "high", "Delete or provide citation"),
    ("it is interesting to note", "medium", "Delete and state directly"),
    ("it is significant that", "medium", "Delete and be specific"),
    ("it can be seen that", "medium", "Delete and state directly"),
    ("it may be argued that", "low", "Consider stating directly"),
]

DEFAULT_WEAK_HEDGING = [
    ("somewhat", "low", "Be more precise or delete"),
    ("quite", "low", "Often deletable or imprecise"),
    ("rather", "low", "Be more precise"),
    ("fairly", "low", "Be more precise or delete"),
]

DEFAULT_CONTEMPORARY_JARGON = [
    ("problematize", "medium", "Use 'question', 'challenge', or be specific"),
    ("unpack", "medium", "Use 'analyze', 'examine', or 'explain'"),
    ("foreground", "medium", "Use 'emphasize' or 'highlight'"),
    ("decentering", "medium", "Be specific about what is being done"),
    ("interrogate", "medium", "Use 'question', 'examine', or 'analyze'"),
    ("gesture toward", "medium", "Use 'suggest', 'indicate', or be direct"),
]


class ClicheDetector:
    """Detector for academic clichés and AI-generated prose markers."""
    
    def __init__(self, config_path: Optional[Path] = None):
        """Initialize with optional config file path."""
        self.patterns: dict[str, list[tuple[str, str, str]]] = {
            "ai_markers": DEFAULT_AI_MARKERS,
            "academic_padding": DEFAULT_ACADEMIC_PADDING,
            "weak_hedging": DEFAULT_WEAK_HEDGING,
            "contemporary_jargon": DEFAULT_CONTEMPORARY_JARGON,
        }
        
        if config_path and config_path.exists():
            self._load_config(config_path)
    
    def _load_config(self, config_path: Path) -> None:
        """Load patterns from YAML config file."""
        with open(config_path) as f:
            config = yaml.safe_load(f)
        
        for category in self.patterns:
            if category in config:
                self.patterns[category] = [
                    (item["pattern"], item["severity"], item["suggestion"])
                    for item in config[category]
                ]
    
    def detect(self, text: str) -> Iterator[ClicheFlag]:
        """Detect all clichés and dispreferred phrases in text."""
        text_lower = text.lower()
        
        for category, patterns in self.patterns.items():
            for pattern, severity, suggestion in patterns:
                # Find all occurrences
                pattern_lower = pattern.lower()
                start = 0
                while True:
                    pos = text_lower.find(pattern_lower, start)
                    if pos == -1:
                        break
                    
                    # Get the actual matched text (preserving case)
                    matched = text[pos:pos + len(pattern)]
                    
                    yield ClicheFlag(
                        pattern=pattern,
                        matched_text=matched,
                        start=pos,
                        end=pos + len(pattern),
                        category=category,
                        severity=severity,
                        suggestion=suggestion
                    )
                    start = pos + 1
    
    def detect_by_severity(
        self, 
        text: str, 
        min_severity: str = "low"
    ) -> Iterator[ClicheFlag]:
        """Detect clichés filtered by minimum severity."""
        severity_order = {"low": 0, "medium": 1, "high": 2}
        min_level = severity_order.get(min_severity, 0)
        
        for flag in self.detect(text):
            if severity_order.get(flag.severity, 0) >= min_level:
                yield flag


def detect_repetitive_structures(text: str) -> list[tuple[str, int]]:
    """Detect repetitive sentence structures (common in AI prose).
    
    Returns list of (pattern, count) tuples for repeated structures.
    """
    # Extract sentence openings
    sentences = re.split(r'[.!?]+\s+', text)
    
    # Get first few words of each sentence
    openings = []
    for sent in sentences:
        words = sent.split()[:3]
        if words:
            opening = " ".join(words).lower()
            openings.append(opening)
    
    # Count repetitions
    from collections import Counter
    counts = Counter(openings)
    
    # Return patterns that appear 3+ times
    return [(pattern, count) for pattern, count in counts.items() if count >= 3]


def detect_balance_formulas(text: str) -> list[tuple[str, int, int]]:
    """Detect overused balance formulas.
    
    Returns list of (matched_text, start, end) tuples.
    """
    balance_patterns = [
        r"on the one hand[,.]?\s+(?:.*?\s+)?on the other hand",
        r"while it is true that[,.]?\s+(?:.*?\s+)?it is also",
        r"although[,.]?\s+(?:.*?\s+)?nevertheless",
        r"not only[,.]?\s+(?:.*?\s+)?but also",
    ]
    
    results = []
    for pattern in balance_patterns:
        for match in re.finditer(pattern, text, re.IGNORECASE | re.DOTALL):
            results.append((match.group(0), match.start(), match.end()))
    
    return results


def ai_prose_score(text: str) -> float:
    """Calculate a score indicating how AI-like the prose sounds.
    
    Returns a score from 0.0 (very human) to 1.0 (very AI-like).
    """
    detector = ClicheDetector()
    
    word_count = len(text.split())
    if word_count == 0:
        return 0.0
    
    # Count AI markers (weighted by severity)
    severity_weights = {"low": 0.5, "medium": 1.0, "high": 2.0}
    weighted_count = sum(
        severity_weights.get(flag.severity, 1.0)
        for flag in detector.detect(text)
        if flag.category == "ai_markers"
    )
    
    # Count repetitive structures
    repetitions = detect_repetitive_structures(text)
    repetition_score = sum(count for _, count in repetitions) / max(len(text.split(".")), 1)
    
    # Normalize and combine
    marker_density = weighted_count / (word_count / 100)
    
    # Sigmoid-like scaling to 0-1 range
    raw_score = (marker_density * 0.3) + (repetition_score * 0.2)
    return min(1.0, raw_score)

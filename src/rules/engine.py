"""Main rule engine combining all deterministic checks."""

import yaml
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator, Optional

from .passive import detect_passive, PassiveFlag
from .cliches import ClicheDetector, ClicheFlag, ai_prose_score
from .rhetorical_negation import detect_rhetorical_negation
from ..utils.scripts import detect_scripts, script_spans, has_non_latin_scripts


@dataclass
class RuleFlag:
    """A unified flag from any rule."""
    rule_id: str
    category: str
    severity: str  # 'info', 'low', 'medium', 'high', 'error'
    text_span: str
    start: int
    end: int
    explanation: str
    suggestion: str
    confidence: float = 1.0
    is_global: bool = True  # vs time-specific or genre-specific


@dataclass
class AnalysisResult:
    """Complete analysis result for a text."""
    text: str
    flags: list[RuleFlag] = field(default_factory=list)
    script_distribution: dict[str, int] = field(default_factory=dict)
    passive_density: float = 0.0
    ai_score: float = 0.0
    word_count: int = 0
    sentence_count: int = 0
    

class RuleEngine:
    """Main rule engine combining all deterministic checks."""
    
    def __init__(self, config_dir: Optional[Path] = None):
        """Initialize the rule engine with optional config directory."""
        self.config_dir = config_dir or Path("config")
        self._load_configs()
    
    def _load_configs(self) -> None:
        """Load configuration files."""
        # Load dispreferred phrases config
        dispreferred_path = self.config_dir / "dispreferred.yaml"
        self.cliche_detector = ClicheDetector(
            dispreferred_path if dispreferred_path.exists() else None
        )
        
        # Load preferences config
        preferences_path = self.config_dir / "preferences.yaml"
        self.preferences = {}
        if preferences_path.exists():
            with open(preferences_path) as f:
                self.preferences = yaml.safe_load(f) or {}
    
    def analyze(self, text: str) -> AnalysisResult:
        """Run all rules on a text and return analysis result."""
        result = AnalysisResult(text=text)
        
        # Basic stats
        result.word_count = len(text.split())
        result.sentence_count = text.count(".") + text.count("!") + text.count("?")
        result.script_distribution = detect_scripts(text)
        
        # Run checks
        result.flags.extend(self._check_passive(text))
        result.flags.extend(self._check_cliches(text))
        result.flags.extend(self._check_scripts(text))
        result.flags.extend(self._check_weak_openings(text))
        result.flags.extend(self._check_nominalizations(text))
        result.flags.extend(self._check_rhetorical_negation(text))
        
        # Calculate scores
        result.passive_density = self._calculate_passive_density(text)
        result.ai_score = ai_prose_score(text)
        
        # Sort flags by position
        result.flags.sort(key=lambda f: f.start)
        
        return result
    
    def _check_passive(self, text: str) -> Iterator[RuleFlag]:
        """Check for passive voice constructions."""
        for flag in detect_passive(text):
            yield RuleFlag(
                rule_id="passive_voice",
                category="syntax",
                severity="low" if flag.confidence < 0.7 else "medium",
                text_span=flag.text,
                start=flag.start,
                end=flag.end,
                explanation=f"Passive voice detected (verb: '{flag.verb}')",
                suggestion=flag.suggestion,
                confidence=flag.confidence
            )
    
    def _check_cliches(self, text: str) -> Iterator[RuleFlag]:
        """Check for clichés and AI markers."""
        for flag in self.cliche_detector.detect(text):
            yield RuleFlag(
                rule_id=f"cliche_{flag.category}",
                category="lexicon",
                severity=flag.severity,
                text_span=flag.matched_text,
                start=flag.start,
                end=flag.end,
                explanation=f"Dispreferred phrase ({flag.category}): '{flag.pattern}'",
                suggestion=flag.suggestion,
                confidence=1.0
            )
    
    def _check_scripts(self, text: str) -> Iterator[RuleFlag]:
        """Check for script-related issues."""
        # Check for non-Latin scripts that might need transliteration
        if has_non_latin_scripts(text):
            for span in script_spans(text):
                if span.script not in ("latin", "other"):
                    # Just note the presence of non-Latin script
                    yield RuleFlag(
                        rule_id="script_detected",
                        category="script",
                        severity="info",
                        text_span=span.text[:50] + ("..." if len(span.text) > 50 else ""),
                        start=span.start,
                        end=span.end,
                        explanation=f"Non-Latin script detected: {span.script}",
                        suggestion="Verify transliteration is provided if needed",
                        confidence=1.0
                    )
    
    def _check_weak_openings(self, text: str) -> Iterator[RuleFlag]:
        """Check for weak sentence openings."""
        import re
        
        weak_patterns = [
            (r"^There (?:is|are|was|were)\b", "Expletive 'there' opening"),
            (r"^It is\b", "Expletive 'it' opening"),
            (r"^This (?:is|was)\b", "Vague 'this' opening"),
        ]
        
        # Split into sentences and check each
        sentences = re.split(r"(?<=[.!?])\s+", text)
        pos = 0
        
        for sent in sentences:
            for pattern, explanation in weak_patterns:
                match = re.match(pattern, sent, re.IGNORECASE)
                if match:
                    yield RuleFlag(
                        rule_id="weak_opening",
                        category="syntax",
                        severity="low",
                        text_span=match.group(0),
                        start=pos,
                        end=pos + match.end(),
                        explanation=explanation,
                        suggestion="Consider a more direct opening",
                        confidence=0.6
                    )
            pos += len(sent) + 1  # +1 for space
    
    def _check_nominalizations(self, text: str) -> Iterator[RuleFlag]:
        """Check for nominalizations that could be verbs."""
        import re
        
        nominalizations = [
            (r"\bmake a determination\b", "determine"),
            (r"\bprovide an explanation\b", "explain"),
            (r"\boffer a description\b", "describe"),
            (r"\bconduct an analysis\b", "analyze"),
            (r"\bperform an examination\b", "examine"),
            (r"\bgive consideration to\b", "consider"),
            (r"\btake into consideration\b", "consider"),
            (r"\bmake a decision\b", "decide"),
            (r"\bcome to a conclusion\b", "conclude"),
            (r"\bhas the ability to\b", "can"),
            (r"\bin order to\b", "to"),
        ]
        
        for pattern, verb_form in nominalizations:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                yield RuleFlag(
                    rule_id="nominalization",
                    category="syntax",
                    severity="low",
                    text_span=match.group(0),
                    start=match.start(),
                    end=match.end(),
                    explanation="Nominalization could be simplified",
                    suggestion=f"Consider using '{verb_form}'",
                    confidence=0.9
                )
    
    def _calculate_passive_density(self, text: str) -> float:
        """Calculate passive constructions per 100 words."""
        from .passive import passive_density
        return passive_density(text)

    def _check_rhetorical_negation(self, text: str) -> Iterator[RuleFlag]:
        """Detect rhetorical-negation constructions ('not X but Y' etc.)."""
        for flag in detect_rhetorical_negation(text):
            yield RuleFlag(
                rule_id=f"rhetorical_negation_{flag.pattern_name}",
                category="rhetoric",
                severity=flag.severity,
                text_span=flag.text,
                start=flag.start,
                end=flag.end,
                explanation=f"Rhetorical negation pattern '{flag.pattern_name}'",
                suggestion=flag.suggestion,
                confidence=0.85,
            )
    
    def flags_by_severity(
        self, 
        result: AnalysisResult, 
        min_severity: str = "low"
    ) -> list[RuleFlag]:
        """Filter flags by minimum severity."""
        severity_order = {"info": 0, "low": 1, "medium": 2, "high": 3, "error": 4}
        min_level = severity_order.get(min_severity, 1)
        
        return [
            f for f in result.flags
            if severity_order.get(f.severity, 1) >= min_level
        ]
    
    def flags_by_category(
        self, 
        result: AnalysisResult, 
        category: str
    ) -> list[RuleFlag]:
        """Filter flags by category."""
        return [f for f in result.flags if f.category == category]

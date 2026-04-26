"""Passive voice detection using pattern matching and heuristics."""

import re
from dataclasses import dataclass
from typing import Iterator


@dataclass
class PassiveFlag:
    """A flagged passive voice construction."""
    text: str
    start: int
    end: int
    verb: str
    confidence: float
    suggestion: str


# Past participles that commonly appear in passive constructions
COMMON_PAST_PARTICIPLES = {
    "accepted", "achieved", "acquired", "added", "addressed", "adopted",
    "affected", "allowed", "analyzed", "applied", "argued", "arranged",
    "asked", "assumed", "attested", "attributed",
    "based", "become", "been", "begun", "believed", "born", "brought", "built",
    "called", "carried", "caused", "changed", "characterized", "chosen",
    "claimed", "classified", "compared", "completed", "composed", "conceived",
    "concluded", "conducted", "confirmed", "connected", "considered",
    "constructed", "contained", "continued", "contributed", "controlled",
    "converted", "covered", "created", "criticized",
    "dated", "decided", "defined", "demonstrated", "derived", "described",
    "designed", "destroyed", "determined", "developed", "directed",
    "discovered", "discussed", "distinguished", "distributed", "divided",
    "documented", "done", "drawn", "driven",
    "employed", "enabled", "encountered", "ended", "enhanced", "established",
    "evaluated", "examined", "expected", "experienced", "explained",
    "expressed", "extended", "extracted",
    "faced", "failed", "featured", "felt", "filled", "finished", "fixed",
    "followed", "forced", "formed", "formulated", "found", "founded",
    "generated", "given", "gone", "governed", "granted", "grown",
    "had", "handled", "happened", "heard", "held", "helped", "hidden",
    "identified", "illustrated", "implemented", "implied", "improved",
    "included", "incorporated", "increased", "indicated", "influenced",
    "informed", "inherited", "initiated", "inspired", "installed",
    "integrated", "intended", "interpreted", "introduced", "invented",
    "investigated", "involved", "isolated",
    "joined", "judged", "justified",
    "kept", "killed", "known",
    "labeled", "laid", "learned", "left", "limited", "linked", "listed",
    "located", "lost",
    "made", "maintained", "managed", "marked", "meant", "measured",
    "mentioned", "met", "modified", "moved",
    "named", "needed", "noted", "noticed",
    "observed", "obtained", "occupied", "offered", "opened", "opposed",
    "ordered", "organized", "originated", "outlined", "overcome", "overlooked",
    "paid", "passed", "perceived", "performed", "permitted", "placed",
    "planned", "played", "pointed", "positioned", "possessed", "predicted",
    "preferred", "prepared", "presented", "preserved", "prevented",
    "produced", "prohibited", "projected", "promoted", "pronounced",
    "proposed", "protected", "proved", "proven", "provided", "published",
    "put",
    "raised", "reached", "read", "realized", "received", "recognized",
    "recommended", "reconstructed", "recorded", "reduced", "referred",
    "reflected", "regarded", "registered", "rejected", "related", "released",
    "remained", "remembered", "removed", "rendered", "repeated", "replaced",
    "reported", "represented", "required", "reserved", "resolved",
    "respected", "restricted", "retained", "returned", "revealed", "reviewed",
    "revised", "ruled", "run",
    "said", "satisfied", "saved", "seen", "selected", "sent", "separated",
    "served", "set", "settled", "shared", "shown", "signed", "situated",
    "solved", "sought", "specialized", "specified", "spoken", "spread",
    "started", "stated", "stored", "strengthened", "stressed", "struck",
    "structured", "studied", "subjected", "submitted", "substituted",
    "succeeded", "suggested", "summarized", "supplied", "supported",
    "supposed", "surrounded", "sustained",
    "taken", "taught", "termed", "tested", "thought", "threatened",
    "thrown", "tied", "told", "traced", "trained", "transcribed",
    "transferred", "transformed", "translated", "transmitted", "treated",
    "tried", "turned", "typed",
    "understood", "undertaken", "united", "updated", "used", "utilized",
    "valued", "varied", "verified", "viewed", "violated",
    "wanted", "warned", "witnessed", "won", "worked", "worn", "written",
}

# Forms of "to be"
BE_FORMS = {"am", "is", "are", "was", "were", "be", "been", "being"}

# Modal auxiliaries
MODALS = {"will", "would", "shall", "should", "can", "could", "may", "might", "must"}

# Pattern for passive constructions: be + (adverb)* + past participle + (by)?
PASSIVE_PATTERN = re.compile(
    r'\b('
    r'(?:' + '|'.join(BE_FORMS) + r')'  # form of "to be"
    r'(?:\s+(?:not|n\'t))?'              # optional negation
    r'(?:\s+\w+ly)?'                     # optional adverb
    r')\s+'
    r'(\w+ed|\w+en|\w+t)'                # past participle (simplified)
    r'(?:\s+by\b)?',                     # optional "by" phrase
    re.IGNORECASE
)

# More specific patterns
PASSIVE_WITH_BY = re.compile(
    r'\b(is|are|was|were|been|being)\s+(\w+(?:ed|en|t))\s+by\b',
    re.IGNORECASE
)


def detect_passive(text: str) -> Iterator[PassiveFlag]:
    """Detect passive voice constructions in text.
    
    Yields PassiveFlag objects for each detected passive construction.
    """
    # Check for explicit passive with "by"
    for match in PASSIVE_WITH_BY.finditer(text):
        verb = match.group(2).lower()
        if verb in COMMON_PAST_PARTICIPLES or verb.endswith(("ed", "en")):
            yield PassiveFlag(
                text=match.group(0),
                start=match.start(),
                end=match.end(),
                verb=verb,
                confidence=0.95,
                suggestion=f"Consider active voice: rephrase to make agent the subject"
            )
    
    # Check for passive without explicit "by"
    for match in PASSIVE_PATTERN.finditer(text):
        verb = match.group(2).lower() if match.lastindex >= 2 else ""
        
        # Skip if already caught by the "by" pattern
        if "by" in text[match.end():match.end()+4].lower():
            continue
        
        # Only flag if verb is a known past participle
        if verb in COMMON_PAST_PARTICIPLES:
            # Check context to reduce false positives
            before = text[max(0, match.start()-20):match.start()]
            
            # Reduce confidence if it looks like a predicate adjective
            confidence = 0.7
            if verb in {"interested", "concerned", "involved", "related", "based"}:
                confidence = 0.5  # Often used as adjectives
            
            yield PassiveFlag(
                text=match.group(0),
                start=match.start(),
                end=match.end(),
                verb=verb,
                confidence=confidence,
                suggestion="Consider whether active voice would be clearer"
            )


def passive_density(text: str) -> float:
    """Calculate the density of passive constructions per sentence.
    
    Returns passive constructions per 100 words.
    """
    passives = list(detect_passive(text))
    word_count = len(text.split())
    
    if word_count == 0:
        return 0.0
    
    return (len(passives) / word_count) * 100


def suggest_active_voice(passive_text: str, context: str = "") -> str:
    """Suggest an active voice alternative for a passive construction.
    
    This is a heuristic suggestion; actual revision requires understanding
    the full sentence context.
    """
    # Extract the verb from the passive construction
    match = re.search(r'(?:is|are|was|were|been|being)\s+(\w+)', passive_text, re.IGNORECASE)
    if not match:
        return "Consider rephrasing in active voice"
    
    verb = match.group(1)
    
    # Check if there's a "by" phrase to identify the agent
    by_match = re.search(r'by\s+(\w+(?:\s+\w+)?)', context, re.IGNORECASE)
    if by_match:
        agent = by_match.group(1)
        return f"Consider: '{agent} {verb}s...' (active voice)"
    
    return f"Consider rephrasing with explicit agent as subject"

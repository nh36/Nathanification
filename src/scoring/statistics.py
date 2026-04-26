"""Style statistics computation from processed corpus."""

import json
import re
from collections import Counter
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional
import statistics

from ..rules.passive import detect_passive
from ..rules.cliches import ClicheDetector
from ..utils.scripts import detect_scripts


@dataclass
class StyleStatistics:
    """Comprehensive style statistics for a corpus or subset."""
    # Basic counts
    total_documents: int = 0
    total_words: int = 0
    total_sentences: int = 0
    total_paragraphs: int = 0
    
    # Sentence statistics
    sentence_length_mean: float = 0.0
    sentence_length_median: float = 0.0
    sentence_length_std: float = 0.0
    sentence_length_min: int = 0
    sentence_length_max: int = 0
    
    # Paragraph statistics
    paragraph_length_mean: float = 0.0
    sentences_per_paragraph_mean: float = 0.0
    
    # Voice and syntax
    passive_density: float = 0.0  # per 100 words
    passive_total: int = 0
    
    # Punctuation habits
    semicolon_density: float = 0.0  # per 1000 words
    colon_density: float = 0.0
    parenthesis_density: float = 0.0
    dash_density: float = 0.0
    
    # Lexical statistics
    type_token_ratio: float = 0.0
    hapax_ratio: float = 0.0  # words appearing only once
    
    # Person usage
    first_person_singular_density: float = 0.0  # I, my, me per 1000 words
    first_person_plural_density: float = 0.0    # we, our, us per 1000 words
    
    # Script usage
    non_latin_density: float = 0.0  # non-Latin chars per 1000 chars
    scripts_found: dict = field(default_factory=dict)
    
    # Top items
    top_words: list = field(default_factory=list)
    top_bigrams: list = field(default_factory=list)
    top_sentence_openings: list = field(default_factory=list)
    
    # Connectives
    connective_counts: dict = field(default_factory=dict)


class StyleAnalyzer:
    """Analyze style from processed corpus JSONL files."""
    
    def __init__(self, processed_dir: Path):
        self.processed_dir = Path(processed_dir)
        self.sentences: list[dict] = []
        self.paragraphs: list[dict] = []
        self.documents: list[dict] = []
        
    def load_data(self, section_filter: Optional[str] = "body") -> None:
        """Load processed JSONL data."""
        # Load sentences
        sents_path = self.processed_dir / "sentences.jsonl"
        if sents_path.exists():
            with open(sents_path, encoding="utf-8") as f:
                for line in f:
                    sent = json.loads(line)
                    if section_filter is None or sent.get("section_type") == section_filter:
                        self.sentences.append(sent)
        
        # Load paragraphs
        paras_path = self.processed_dir / "paragraphs.jsonl"
        if paras_path.exists():
            with open(paras_path, encoding="utf-8") as f:
                for line in f:
                    para = json.loads(line)
                    if section_filter is None or para.get("section_type") == section_filter:
                        self.paragraphs.append(para)
        
        # Load documents
        docs_path = self.processed_dir / "documents.jsonl"
        if docs_path.exists():
            with open(docs_path, encoding="utf-8") as f:
                for line in f:
                    self.documents.append(json.loads(line))
    
    def compute_statistics(self) -> StyleStatistics:
        """Compute comprehensive style statistics."""
        stats = StyleStatistics()
        
        if not self.sentences:
            return stats
        
        # Basic counts
        stats.total_documents = len(self.documents)
        stats.total_sentences = len(self.sentences)
        stats.total_paragraphs = len(self.paragraphs)
        
        # Gather all text
        all_text = " ".join(s["text"] for s in self.sentences)
        all_words = all_text.lower().split()
        stats.total_words = len(all_words)
        
        # Sentence length statistics
        sent_lengths = [s["word_count"] for s in self.sentences if s["word_count"] > 0]
        if sent_lengths:
            stats.sentence_length_mean = statistics.mean(sent_lengths)
            stats.sentence_length_median = statistics.median(sent_lengths)
            stats.sentence_length_std = statistics.stdev(sent_lengths) if len(sent_lengths) > 1 else 0
            stats.sentence_length_min = min(sent_lengths)
            stats.sentence_length_max = max(sent_lengths)
        
        # Paragraph statistics
        para_lengths = [p["word_count"] for p in self.paragraphs if p["word_count"] > 0]
        if para_lengths:
            stats.paragraph_length_mean = statistics.mean(para_lengths)
        
        sents_per_para = [p["sentence_count"] for p in self.paragraphs if p["sentence_count"] > 0]
        if sents_per_para:
            stats.sentences_per_paragraph_mean = statistics.mean(sents_per_para)
        
        # Passive voice (sample for performance)
        sample_size = min(10000, len(self.sentences))
        sample_text = " ".join(s["text"] for s in self.sentences[:sample_size])
        passives = list(detect_passive(sample_text))
        sample_words = len(sample_text.split())
        stats.passive_density = (len(passives) / sample_words * 100) if sample_words > 0 else 0
        stats.passive_total = int(stats.passive_density * stats.total_words / 100)
        
        # Punctuation habits
        if stats.total_words > 0:
            stats.semicolon_density = all_text.count(";") / stats.total_words * 1000
            stats.colon_density = all_text.count(":") / stats.total_words * 1000
            stats.parenthesis_density = all_text.count("(") / stats.total_words * 1000
            stats.dash_density = (all_text.count("—") + all_text.count("–")) / stats.total_words * 1000
        
        # Type-token ratio (on sample)
        sample_words_list = all_words[:100000]
        if sample_words_list:
            types = set(sample_words_list)
            stats.type_token_ratio = len(types) / len(sample_words_list)
            
            # Hapax legomena
            word_counts = Counter(sample_words_list)
            hapax = sum(1 for w, c in word_counts.items() if c == 1)
            stats.hapax_ratio = hapax / len(types) if types else 0
        
        # Person usage
        first_sing = {"i", "my", "me", "myself"}
        first_plur = {"we", "our", "us", "ourselves"}
        
        first_sing_count = sum(1 for w in all_words if w in first_sing)
        first_plur_count = sum(1 for w in all_words if w in first_plur)
        
        if stats.total_words > 0:
            stats.first_person_singular_density = first_sing_count / stats.total_words * 1000
            stats.first_person_plural_density = first_plur_count / stats.total_words * 1000
        
        # Script usage
        all_scripts = Counter()
        for sent in self.sentences:
            if "scripts" in sent:
                for script, count in sent["scripts"].items():
                    all_scripts[script] += count
        
        stats.scripts_found = dict(all_scripts.most_common(10))
        total_chars = sum(all_scripts.values())
        non_latin = sum(c for s, c in all_scripts.items() if s != "latin")
        stats.non_latin_density = (non_latin / total_chars * 1000) if total_chars > 0 else 0
        
        # Top words (excluding stopwords)
        stopwords = {
            "the", "a", "an", "of", "to", "in", "and", "is", "that", "for",
            "it", "as", "with", "was", "are", "be", "this", "on", "at", "by",
            "from", "or", "which", "but", "not", "have", "has", "had", "been",
            "were", "their", "its", "can", "will", "would", "there", "if", "than",
            "also", "into", "only", "such", "when", "other", "more", "these",
            "some", "all", "may", "so", "one", "about", "no", "what", "who",
        }
        
        content_words = [w for w in all_words if w not in stopwords and len(w) > 2 and w.isalpha()]
        stats.top_words = Counter(content_words).most_common(50)
        
        # Bigrams
        bigrams = [f"{all_words[i]} {all_words[i+1]}" for i in range(len(all_words)-1)]
        content_bigrams = [b for b in bigrams if not any(w in stopwords for w in b.split()[:1])]
        stats.top_bigrams = Counter(content_bigrams).most_common(30)
        
        # Sentence openings
        openings = []
        for sent in self.sentences:
            words = sent["text"].split()[:3]
            if words:
                openings.append(" ".join(words))
        stats.top_sentence_openings = Counter(openings).most_common(30)
        
        # Connective analysis
        connectives = [
            "however", "moreover", "nonetheless", "nevertheless", "therefore",
            "thus", "hence", "accordingly", "consequently", "furthermore",
            "although", "though", "whereas", "while", "since", "because",
            "indeed", "certainly", "clearly", "obviously", "apparently",
            "perhaps", "possibly", "probably", "presumably",
            "specifically", "particularly", "especially", "notably",
            "first", "second", "third", "finally", "lastly",
            "similarly", "likewise", "conversely", "alternatively",
        ]
        
        for conn in connectives:
            count = sum(1 for w in all_words if w == conn)
            if count > 0:
                stats.connective_counts[conn] = count
        
        return stats
    
    def compute_by_year(self) -> dict[int, StyleStatistics]:
        """Compute statistics broken down by year."""
        by_year = {}
        
        # Group sentences by year
        year_sentences = {}
        for sent in self.sentences:
            year = sent.get("year")
            if year:
                if year not in year_sentences:
                    year_sentences[year] = []
                year_sentences[year].append(sent)
        
        for year, sents in sorted(year_sentences.items()):
            analyzer = StyleAnalyzer(self.processed_dir)
            analyzer.sentences = sents
            analyzer.paragraphs = [p for p in self.paragraphs if p.get("year") == year]
            analyzer.documents = [d for d in self.documents if d.get("year") == year]
            by_year[year] = analyzer.compute_statistics()
        
        return by_year
    
    def compute_by_genre(self) -> dict[str, StyleStatistics]:
        """Compute statistics broken down by genre."""
        by_genre = {}
        
        # Group by genre
        genre_sentences = {}
        for sent in self.sentences:
            genre = sent.get("genre", "unknown")
            if genre not in genre_sentences:
                genre_sentences[genre] = []
            genre_sentences[genre].append(sent)
        
        for genre, sents in genre_sentences.items():
            analyzer = StyleAnalyzer(self.processed_dir)
            analyzer.sentences = sents
            analyzer.paragraphs = [p for p in self.paragraphs if p.get("genre") == genre]
            analyzer.documents = [d for d in self.documents if d.get("genre") == genre]
            by_genre[genre] = analyzer.compute_statistics()
        
        return by_genre


def generate_style_profile(
    processed_dir: str,
    output_dir: str = "style_profile"
) -> dict:
    """Generate comprehensive style profile from processed corpus."""
    processed_dir = Path(processed_dir)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    analyzer = StyleAnalyzer(processed_dir)
    analyzer.load_data(section_filter="body")  # Only body text, not quotes/bibliography
    
    print(f"Loaded {len(analyzer.sentences)} sentences for analysis...")
    
    # Global statistics
    print("Computing global statistics...")
    global_stats = analyzer.compute_statistics()
    
    with open(output_dir / "global_profile.json", "w") as f:
        json.dump(asdict(global_stats), f, indent=2, ensure_ascii=False)
    
    # By year
    print("Computing chronological profiles...")
    by_year = analyzer.compute_by_year()
    
    with open(output_dir / "chronological_profiles.json", "w") as f:
        json.dump({str(y): asdict(s) for y, s in by_year.items()}, f, indent=2)
    
    # By genre
    print("Computing genre profiles...")
    by_genre = analyzer.compute_by_genre()
    
    with open(output_dir / "genre_profiles.json", "w") as f:
        json.dump({g: asdict(s) for g, s in by_genre.items()}, f, indent=2)
    
    # Identify stable vs variable features
    print("Identifying stable features...")
    stable, variable = _identify_stable_features(by_year)
    
    with open(output_dir / "stable_features.json", "w") as f:
        json.dump(stable, f, indent=2)
    
    with open(output_dir / "variable_features.json", "w") as f:
        json.dump(variable, f, indent=2)
    
    print(f"Style profile saved to {output_dir}/")
    
    return {
        "global": global_stats,
        "by_year": by_year,
        "by_genre": by_genre,
    }


def _identify_stable_features(by_year: dict[int, StyleStatistics]) -> tuple[dict, dict]:
    """Identify which features are stable vs variable over time."""
    if len(by_year) < 3:
        return {}, {}
    
    features = [
        "sentence_length_mean",
        "passive_density",
        "semicolon_density",
        "colon_density",
        "parenthesis_density",
        "first_person_singular_density",
        "first_person_plural_density",
    ]
    
    stable = {}
    variable = {}
    
    for feature in features:
        values = [getattr(stats, feature) for stats in by_year.values() if getattr(stats, feature, 0) > 0]
        if len(values) < 3:
            continue
        
        mean = statistics.mean(values)
        std = statistics.stdev(values)
        cv = std / mean if mean > 0 else 0  # coefficient of variation
        
        info = {
            "mean": round(mean, 3),
            "std": round(std, 3),
            "cv": round(cv, 3),
            "min": round(min(values), 3),
            "max": round(max(values), 3),
        }
        
        # CV < 0.2 = stable, > 0.4 = variable
        if cv < 0.2:
            stable[feature] = info
        elif cv > 0.4:
            variable[feature] = info
    
    return stable, variable

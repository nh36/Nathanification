"""Diachronic style analysis - tracking changes over time."""

import json
from pathlib import Path
from dataclasses import asdict
from typing import Optional

from .statistics import StyleAnalyzer, StyleStatistics


def analyze_diachronic_trends(
    processed_dir: str,
    output_dir: str = "style_profile"
) -> dict:
    """Analyze how Nathan's style has changed over time.
    
    Returns analysis of:
    - Early period (2004-2010)
    - Middle period (2011-2017)
    - Recent period (2018-2025)
    - Feature trends over time
    """
    processed_dir = Path(processed_dir)
    output_dir = Path(output_dir)
    
    analyzer = StyleAnalyzer(processed_dir)
    analyzer.load_data(section_filter="body")
    
    # Define periods
    periods = {
        "early": (2004, 2010),
        "middle": (2011, 2017),
        "recent": (2018, 2025),
    }
    
    period_stats = {}
    
    for period_name, (start_year, end_year) in periods.items():
        # Filter data for this period
        period_analyzer = StyleAnalyzer(processed_dir)
        period_analyzer.sentences = [
            s for s in analyzer.sentences 
            if s.get("year") and start_year <= s["year"] <= end_year
        ]
        period_analyzer.paragraphs = [
            p for p in analyzer.paragraphs
            if p.get("year") and start_year <= p["year"] <= end_year
        ]
        period_analyzer.documents = [
            d for d in analyzer.documents
            if d.get("year") and start_year <= d["year"] <= end_year
        ]
        
        if period_analyzer.sentences:
            period_stats[period_name] = period_analyzer.compute_statistics()
    
    # Compute year-by-year stats
    yearly_stats = analyzer.compute_by_year()
    
    # Identify trends
    trends = _compute_trends(yearly_stats)
    
    # Generate report
    report = _generate_diachronic_report(period_stats, yearly_stats, trends)
    
    # Save outputs
    with open(output_dir / "diachronic_analysis.json", "w") as f:
        json.dump({
            "periods": {k: asdict(v) for k, v in period_stats.items()},
            "trends": trends,
        }, f, indent=2)
    
    with open(output_dir / "diachronic_report.md", "w") as f:
        f.write(report)
    
    return {
        "periods": period_stats,
        "yearly": yearly_stats,
        "trends": trends,
    }


def _compute_trends(yearly_stats: dict[int, StyleStatistics]) -> dict:
    """Compute trends for key features over time."""
    if len(yearly_stats) < 5:
        return {}
    
    features = [
        ("sentence_length_mean", "Sentence length"),
        ("passive_density", "Passive voice usage"),
        ("semicolon_density", "Semicolon usage"),
        ("colon_density", "Colon usage"),
        ("parenthesis_density", "Parenthesis usage"),
        ("first_person_singular_density", "First person singular (I)"),
        ("first_person_plural_density", "First person plural (we)"),
    ]
    
    trends = {}
    
    for feature, label in features:
        yearly_values = []
        for year in sorted(yearly_stats.keys()):
            value = getattr(yearly_stats[year], feature, 0)
            if value > 0:
                yearly_values.append((year, value))
        
        if len(yearly_values) < 5:
            continue
        
        # Split into early and recent halves
        mid = len(yearly_values) // 2
        early_vals = [v for _, v in yearly_values[:mid]]
        recent_vals = [v for _, v in yearly_values[mid:]]
        
        early_mean = sum(early_vals) / len(early_vals) if early_vals else 0
        recent_mean = sum(recent_vals) / len(recent_vals) if recent_vals else 0
        
        # Calculate trend direction and magnitude
        if early_mean > 0:
            change_pct = ((recent_mean - early_mean) / early_mean) * 100
        else:
            change_pct = 0
        
        if abs(change_pct) < 10:
            direction = "stable"
        elif change_pct > 0:
            direction = "increasing"
        else:
            direction = "decreasing"
        
        trends[feature] = {
            "label": label,
            "early_mean": round(early_mean, 3),
            "recent_mean": round(recent_mean, 3),
            "change_percent": round(change_pct, 1),
            "direction": direction,
            "yearly_values": [(y, round(v, 3)) for y, v in yearly_values],
        }
    
    return trends


def _generate_diachronic_report(
    period_stats: dict[str, StyleStatistics],
    yearly_stats: dict[int, StyleStatistics],
    trends: dict
) -> str:
    """Generate markdown report of diachronic analysis."""
    lines = [
        "# Diachronic Style Analysis",
        "",
        "Analysis of how Nathan Hill's writing style has evolved from 2004 to 2025.",
        "",
        "---",
        "",
        "## Period Comparison",
        "",
    ]
    
    # Period comparison table
    lines.extend([
        "| Metric | Early (2004-2010) | Middle (2011-2017) | Recent (2018-2025) |",
        "|--------|-------------------|--------------------|--------------------|",
    ])
    
    metrics = [
        ("total_documents", "Documents"),
        ("total_words", "Words"),
        ("sentence_length_mean", "Sentence length (mean)"),
        ("passive_density", "Passive voice (per 100 words)"),
        ("semicolon_density", "Semicolons (per 1000 words)"),
        ("colon_density", "Colons (per 1000 words)"),
        ("first_person_singular_density", "First person 'I' (per 1000 words)"),
        ("first_person_plural_density", "First person 'we' (per 1000 words)"),
    ]
    
    for attr, label in metrics:
        values = []
        for period in ["early", "middle", "recent"]:
            if period in period_stats:
                val = getattr(period_stats[period], attr, 0)
                if isinstance(val, float):
                    values.append(f"{val:.2f}")
                else:
                    values.append(f"{val:,}")
            else:
                values.append("—")
        lines.append(f"| {label} | {values[0]} | {values[1]} | {values[2]} |")
    
    lines.extend(["", "---", "", "## Trend Analysis", ""])
    
    # Trends
    for feature, info in trends.items():
        emoji = {"increasing": "📈", "decreasing": "📉", "stable": "➡️"}.get(info["direction"], "")
        lines.extend([
            f"### {info['label']} {emoji}",
            "",
            f"- **Direction:** {info['direction']}",
            f"- **Early mean:** {info['early_mean']}",
            f"- **Recent mean:** {info['recent_mean']}",
            f"- **Change:** {info['change_percent']:+.1f}%",
            "",
        ])
    
    # Stable features
    lines.extend([
        "---",
        "",
        "## Key Findings",
        "",
        "### Stable Features (consistent across career)",
        "",
    ])
    
    stable = [f for f, info in trends.items() if info["direction"] == "stable"]
    for f in stable:
        lines.append(f"- {trends[f]['label']}")
    
    lines.extend([
        "",
        "### Changing Features",
        "",
    ])
    
    changing = [f for f, info in trends.items() if info["direction"] != "stable"]
    for f in changing:
        direction = "↑" if trends[f]["direction"] == "increasing" else "↓"
        lines.append(f"- {trends[f]['label']}: {direction} {abs(trends[f]['change_percent']):.0f}% change")
    
    lines.extend([
        "",
        "---",
        "",
        "## Implications for Style Rules",
        "",
        "Based on this analysis:",
        "",
    ])
    
    # Generate recommendations
    for f, info in trends.items():
        if info["direction"] == "stable":
            lines.append(f"- **{info['label']}**: Can be enforced as a consistent preference (stable across career)")
        elif info["direction"] == "increasing":
            lines.append(f"- **{info['label']}**: Use recent values as reference (style has evolved)")
        else:
            lines.append(f"- **{info['label']}**: Use recent values as reference (style has evolved)")
    
    return "\n".join(lines)


def identify_period_specific_features(
    processed_dir: str,
    output_dir: str = "style_profile"
) -> dict:
    """Identify features that differ significantly by period or genre."""
    processed_dir = Path(processed_dir)
    
    analyzer = StyleAnalyzer(processed_dir)
    analyzer.load_data(section_filter="body")
    
    # Compare by genre
    genre_stats = analyzer.compute_by_genre()
    
    genre_differences = {}
    features = ["sentence_length_mean", "passive_density", "first_person_singular_density"]
    
    for feature in features:
        values = {g: getattr(s, feature, 0) for g, s in genre_stats.items() if getattr(s, feature, 0) > 0}
        if len(values) >= 2:
            mean_val = sum(values.values()) / len(values)
            deviations = {g: ((v - mean_val) / mean_val * 100) if mean_val else 0 for g, v in values.items()}
            genre_differences[feature] = {
                "values": {g: round(v, 3) for g, v in values.items()},
                "deviations_percent": {g: round(d, 1) for g, d in deviations.items()},
            }
    
    # Save
    with open(Path(output_dir) / "genre_differences.json", "w") as f:
        json.dump(genre_differences, f, indent=2)
    
    return genre_differences

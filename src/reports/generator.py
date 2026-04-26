"""Report generation for Nathanification analysis."""

import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Optional

from ..rules.engine import AnalysisResult, RuleFlag


def generate_markdown_report(
    result: AnalysisResult,
    title: str = "Nathanification Analysis Report",
    include_text: bool = False
) -> str:
    """Generate a markdown report from analysis results."""
    lines = [
        f"# {title}",
        "",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "---",
        "",
        "## Summary",
        "",
        f"- **Word count:** {result.word_count}",
        f"- **Sentence count:** {result.sentence_count}",
        f"- **Passive voice density:** {result.passive_density:.1f} per 100 words",
        f"- **AI prose score:** {result.ai_score:.2f} (0=human, 1=AI-like)",
        f"- **Total flags:** {len(result.flags)}",
        "",
    ]
    
    # Script distribution
    if result.script_distribution:
        lines.extend([
            "### Script Distribution",
            "",
        ])
        for script, count in sorted(result.script_distribution.items(), key=lambda x: -x[1]):
            lines.append(f"- **{script}:** {count} characters")
        lines.append("")
    
    # Flags by severity
    severity_counts = {}
    for flag in result.flags:
        severity_counts[flag.severity] = severity_counts.get(flag.severity, 0) + 1
    
    if severity_counts:
        lines.extend([
            "### Issues by Severity",
            "",
        ])
        for severity in ["error", "high", "medium", "low", "info"]:
            if severity in severity_counts:
                lines.append(f"- **{severity.upper()}:** {severity_counts[severity]}")
        lines.append("")
    
    # Flags by category
    category_counts = {}
    for flag in result.flags:
        category_counts[flag.category] = category_counts.get(flag.category, 0) + 1
    
    if category_counts:
        lines.extend([
            "### Issues by Category",
            "",
        ])
        for category, count in sorted(category_counts.items()):
            lines.append(f"- **{category}:** {count}")
        lines.append("")
    
    # Detailed flags
    lines.extend([
        "---",
        "",
        "## Detailed Findings",
        "",
    ])
    
    # Group by category
    categories = {}
    for flag in result.flags:
        if flag.category not in categories:
            categories[flag.category] = []
        categories[flag.category].append(flag)
    
    for category, flags in sorted(categories.items()):
        lines.extend([
            f"### {category.title().replace('_', ' ')}",
            "",
        ])
        
        for i, flag in enumerate(flags, 1):
            severity_emoji = {
                "error": "🔴",
                "high": "🟠", 
                "medium": "🟡",
                "low": "🔵",
                "info": "⚪"
            }.get(flag.severity, "⚪")
            
            lines.extend([
                f"**{i}. {severity_emoji} {flag.rule_id}** (confidence: {flag.confidence:.0%})",
                "",
                f"> {flag.text_span}",
                "",
                f"- **Explanation:** {flag.explanation}",
                f"- **Suggestion:** {flag.suggestion}",
                "",
            ])
    
    # Include analyzed text if requested
    if include_text:
        lines.extend([
            "---",
            "",
            "## Analyzed Text",
            "",
            "```",
            result.text[:5000] + ("..." if len(result.text) > 5000 else ""),
            "```",
            "",
        ])
    
    return "\n".join(lines)


def generate_json_report(result: AnalysisResult) -> str:
    """Generate a JSON report from analysis results."""
    report = {
        "generated": datetime.now().isoformat(),
        "summary": {
            "word_count": result.word_count,
            "sentence_count": result.sentence_count,
            "passive_density": result.passive_density,
            "ai_score": result.ai_score,
            "total_flags": len(result.flags),
        },
        "script_distribution": result.script_distribution,
        "flags": [
            {
                "rule_id": f.rule_id,
                "category": f.category,
                "severity": f.severity,
                "text_span": f.text_span,
                "start": f.start,
                "end": f.end,
                "explanation": f.explanation,
                "suggestion": f.suggestion,
                "confidence": f.confidence,
            }
            for f in result.flags
        ],
    }
    return json.dumps(report, indent=2, ensure_ascii=False)


def generate_annotated_text(
    result: AnalysisResult,
    min_severity: str = "low"
) -> str:
    """Generate text with inline annotations for flags.
    
    Uses markdown-style annotations: ==flagged text=={explanation}
    """
    text = result.text
    severity_order = {"info": 0, "low": 1, "medium": 2, "high": 3, "error": 4}
    min_level = severity_order.get(min_severity, 1)
    
    # Filter and sort flags by position (reverse order for safe insertion)
    flags = [
        f for f in result.flags 
        if severity_order.get(f.severity, 1) >= min_level
    ]
    flags.sort(key=lambda f: f.start, reverse=True)
    
    # Insert annotations from end to beginning
    for flag in flags:
        annotation = f"=={flag.text_span}==^[{flag.explanation}: {flag.suggestion}]"
        text = text[:flag.start] + annotation + text[flag.end:]
    
    return text


def save_report(
    result: AnalysisResult,
    output_dir: Path,
    base_name: str = "report"
) -> dict[str, Path]:
    """Save all report formats to output directory.
    
    Returns dictionary mapping format names to file paths.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    outputs = {}
    
    # Markdown report
    md_path = output_dir / f"{base_name}.md"
    md_path.write_text(generate_markdown_report(result))
    outputs["markdown"] = md_path
    
    # JSON report
    json_path = output_dir / f"{base_name}.json"
    json_path.write_text(generate_json_report(result))
    outputs["json"] = json_path
    
    # Annotated text
    annotated_path = output_dir / f"{base_name}_annotated.md"
    annotated_path.write_text(generate_annotated_text(result))
    outputs["annotated"] = annotated_path
    
    return outputs

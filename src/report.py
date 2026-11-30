"""Render assessment results as JSON and Markdown."""

from __future__ import annotations

from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any

from .engine import AssessmentResult

SYNTHETIC_DISCLAIMER = (
    "Scores reflect self-reported maturity levels. Figures produced from sample "
    "or synthetic responses are illustrative only and must not be presented as "
    "real-world benchmark results."
)


def result_to_dict(result: AssessmentResult) -> dict[str, Any]:
    return {
        "generated_utc": datetime.now(UTC).isoformat(),
        "framework": {
            "name": result.framework_name,
            "version": result.framework_version,
        },
        "overall": {
            "percent": result.overall_percent,
            "maturity_label": result.overall_level_label,
        },
        "answered": result.answered,
        "total": result.total,
        "domain_scores": [asdict(d) for d in result.domain_scores],
        "gaps": result.gaps,
        "roadmap": [asdict(item) for item in result.roadmap],
        "meta": result.meta,
        "disclaimer": SYNTHETIC_DISCLAIMER,
    }


def result_to_markdown(result: AssessmentResult) -> str:
    lines: list[str] = []
    lines.append(f"# {result.framework_name}")
    lines.append("")
    org = result.meta.get("organisation")
    if org:
        lines.append(f"**Organisation:** {org}")
    lines.append(f"**Overall maturity:** {result.overall_percent}% ({result.overall_level_label})")
    lines.append(f"**Questions answered:** {result.answered} / {result.total}")
    lines.append("")

    lines.append("## Domain scores")
    lines.append("")
    lines.append("| Domain | Maturity | Status |")
    lines.append("| --- | --- | --- |")
    for d in result.domain_scores:
        status = "Gap" if d.is_gap else "On track"
        lines.append(f"| {d.name} | {d.percent}% | {status} |")
    lines.append("")

    lines.append("## Prioritised roadmap")
    lines.append("")
    for bucket, heading in (
        ("quick win", "Quick wins (high impact, low effort)"),
        ("strategic", "Strategic improvements"),
        ("maintenance", "Maintain (already at target)"),
    ):
        items = [it for it in result.roadmap if it.priority == bucket]
        if not items:
            continue
        lines.append(f"### {heading}")
        lines.append("")
        for it in items:
            lines.append(
                f"- **[{it.question_id}] {it.domain}** "
                f"(level {it.current_level} to {it.target_level}, "
                f"effort: {it.effort}, impact: {it.impact})"
            )
            if it.recommendation:
                lines.append(f"  - {it.recommendation}")
            if it.reference:
                lines.append(f"  - Reference: {it.reference}")
        lines.append("")

    lines.append("---")
    lines.append(f"_{SYNTHETIC_DISCLAIMER}_")
    lines.append("")
    return "\n".join(lines)

"""Scoring and roadmap logic for the digital readiness assessment.

Given a :class:`~src.framework.Framework` and a set of responses (one maturity
level per question), this module validates the input, computes weighted maturity
scores per domain and overall, and produces a prioritised improvement roadmap.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .framework import Framework, Question

# Numeric rank used to order roadmap items. "Quick wins" are high impact and low
# effort; strategic items are high impact but higher effort.
_IMPACT_RANK = {"high": 3, "medium": 2, "low": 1}
_EFFORT_RANK = {"low": 1, "medium": 2, "high": 3}


class ResponseError(ValueError):
    """Raised when a set of responses is invalid for a framework."""


@dataclass(frozen=True)
class DomainScore:
    domain_id: str
    name: str
    score: float
    max_score: float
    percent: float
    is_gap: bool
    answered: int
    total: int


@dataclass(frozen=True)
class RoadmapItem:
    question_id: str
    domain: str
    title: str
    current_level: int
    target_level: int
    effort: str
    impact: str
    priority: str  # "quick win" | "strategic" | "maintenance"
    recommendation: str
    reference: str


@dataclass(frozen=True)
class AssessmentResult:
    framework_name: str
    framework_version: str
    overall_percent: float
    overall_level_label: str
    domain_scores: list[DomainScore]
    gaps: list[str]
    roadmap: list[RoadmapItem]
    answered: int
    total: int
    meta: dict[str, Any] = field(default_factory=dict)


def validate_responses(framework: Framework, responses: dict[str, Any]) -> dict[str, int]:
    """Validate and normalise responses against a framework.

    Returns a clean ``{question_id: level}`` mapping. Raises :class:`ResponseError`
    with a human-readable message describing every problem found.
    """
    if not isinstance(responses, dict):
        raise ResponseError("Responses must be a mapping of question id to maturity level")

    valid_ids = set(framework.question_ids())
    lo, hi = framework.min_level, framework.max_level

    errors: list[str] = []
    cleaned: dict[str, int] = {}

    unknown = sorted(set(responses) - valid_ids)
    if unknown:
        errors.append(f"Unknown question id(s): {', '.join(unknown)}")

    for qid in framework.question_ids():
        if qid not in responses:
            errors.append(f"Missing response for question '{qid}'")
            continue
        raw = responses[qid]
        try:
            level = int(raw)
        except (TypeError, ValueError):
            errors.append(f"Response for '{qid}' must be a whole number, got {raw!r}")
            continue
        if not lo <= level <= hi:
            errors.append(f"Response for '{qid}' must be between {lo} and {hi}, got {level}")
            continue
        cleaned[qid] = level

    if errors:
        raise ResponseError("; ".join(errors))
    return cleaned


def load_responses(path: Path | str) -> dict[str, Any]:
    """Load responses from a YAML/JSON file.

    Accepts either a bare ``{question_id: level}`` mapping or a document with a
    top-level ``responses`` key (plus optional metadata such as organisation).
    """
    path = Path(path)
    if not path.exists():
        raise ResponseError(f"Responses file not found: {path}")
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ResponseError(f"Could not parse responses file {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ResponseError("Responses file must contain a mapping")
    return raw


def split_meta(raw: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Separate the responses mapping from surrounding metadata."""
    if "responses" in raw and isinstance(raw["responses"], dict):
        meta = {k: v for k, v in raw.items() if k != "responses"}
        return raw["responses"], meta
    return raw, {}


def _priority(question: Question, level: int, max_level: int) -> str:
    if level >= max_level:
        return "maintenance"
    if question.effort == "low" and _IMPACT_RANK[question.impact] >= 2:
        return "quick win"
    return "strategic"


def _roadmap_sort_key(item: RoadmapItem) -> tuple:
    priority_order = {"quick win": 0, "strategic": 1, "maintenance": 2}
    gap = item.target_level - item.current_level
    return (
        priority_order.get(item.priority, 3),
        -_IMPACT_RANK.get(item.impact, 0),
        _EFFORT_RANK.get(item.effort, 0),
        -gap,
        item.question_id,
    )


def build_roadmap(framework: Framework, responses: dict[str, int]) -> list[RoadmapItem]:
    """Build a prioritised roadmap from validated responses."""
    max_level = framework.max_level
    items: list[RoadmapItem] = []
    for domain in framework.domains:
        for question in domain.questions:
            level = responses[question.id]
            if level >= max_level:
                continue
            items.append(
                RoadmapItem(
                    question_id=question.id,
                    domain=domain.name,
                    title=question.text,
                    current_level=level,
                    target_level=max_level,
                    effort=question.effort,
                    impact=question.impact,
                    priority=_priority(question, level, max_level),
                    recommendation=question.recommendation,
                    reference=question.reference,
                )
            )
    items.sort(key=_roadmap_sort_key)
    return items


def score(framework: Framework, responses: dict[str, Any]) -> AssessmentResult:
    """Validate responses and compute the full assessment result."""
    cleaned = validate_responses(framework, responses)
    max_level = framework.max_level

    domain_scores: list[DomainScore] = []
    weighted_total = 0.0
    weighted_max = 0.0
    answered = 0

    for domain in framework.domains:
        d_score = 0.0
        d_max = 0.0
        for question in domain.questions:
            level = cleaned[question.id]
            d_score += level * question.weight
            d_max += max_level * question.weight
            answered += 1
        percent = round(100.0 * d_score / d_max, 1) if d_max else 0.0
        domain_scores.append(
            DomainScore(
                domain_id=domain.id,
                name=domain.name,
                score=round(d_score, 2),
                max_score=round(d_max, 2),
                percent=percent,
                is_gap=percent < framework.gap_threshold_percent,
                answered=len(domain.questions),
                total=len(domain.questions),
            )
        )
        weighted_total += d_score * domain.weight
        weighted_max += d_max * domain.weight

    overall_percent = round(100.0 * weighted_total / weighted_max, 1) if weighted_max else 0.0
    overall_level_label = _label_for_percent(framework, overall_percent)
    gaps = [d.domain_id for d in domain_scores if d.is_gap]
    roadmap = build_roadmap(framework, cleaned)

    return AssessmentResult(
        framework_name=framework.name,
        framework_version=framework.version,
        overall_percent=overall_percent,
        overall_level_label=overall_level_label,
        domain_scores=domain_scores,
        gaps=gaps,
        roadmap=roadmap,
        answered=answered,
        total=len(framework.question_ids()),
    )


def _label_for_percent(framework: Framework, percent: float) -> str:
    """Map an overall percentage back to the nearest maturity-scale label."""
    span = framework.max_level - framework.min_level or 1
    approx_level = framework.min_level + (percent / 100.0) * span
    nearest = min(framework.maturity_scale, key=lambda lv: abs(lv.level - approx_level))
    return nearest.label

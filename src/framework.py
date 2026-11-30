"""Load and represent the digital readiness assessment framework.

The framework is defined in a YAML document (``src/data/framework.yaml`` by
default). This module parses it into immutable dataclasses and validates its
structure so the rest of the application can rely on well-formed data.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

DATA_DIR = Path(__file__).resolve().parent / "data"
DEFAULT_FRAMEWORK_PATH = DATA_DIR / "framework.yaml"
DEFAULT_SAMPLE_RESPONSES_PATH = DATA_DIR / "sample_responses.yaml"

_VALID_EFFORT = {"low", "medium", "high"}
_VALID_IMPACT = {"low", "medium", "high"}


class FrameworkError(ValueError):
    """Raised when a framework document is missing or malformed."""


@dataclass(frozen=True)
class MaturityLevel:
    level: int
    label: str
    description: str


@dataclass(frozen=True)
class Question:
    id: str
    text: str
    weight: float
    effort: str
    impact: str
    recommendation: str
    reference: str = ""


@dataclass(frozen=True)
class Domain:
    id: str
    name: str
    description: str
    weight: float
    questions: list[Question] = field(default_factory=list)


@dataclass(frozen=True)
class Framework:
    name: str
    version: str
    description: str
    gap_threshold_percent: float
    maturity_scale: list[MaturityLevel]
    domains: list[Domain]

    @property
    def min_level(self) -> int:
        return min(level.level for level in self.maturity_scale)

    @property
    def max_level(self) -> int:
        return max(level.level for level in self.maturity_scale)

    @property
    def questions(self) -> list[Question]:
        return [q for d in self.domains for q in d.questions]

    def question_ids(self) -> list[str]:
        return [q.id for q in self.questions]

    def domain_for(self, question_id: str) -> Domain:
        for domain in self.domains:
            if any(q.id == question_id for q in domain.questions):
                return domain
        raise KeyError(question_id)


def _require(mapping: Any, key: str, context: str) -> Any:
    if not isinstance(mapping, dict):
        raise FrameworkError(f"{context} must be a mapping, got {type(mapping).__name__}")
    if key not in mapping:
        raise FrameworkError(f"{context} is missing required key '{key}'")
    return mapping[key]


def _parse_question(raw: Any, domain_id: str) -> Question:
    context = f"Question in domain '{domain_id}'"
    qid = str(_require(raw, "id", context)).strip()
    if not qid:
        raise FrameworkError(f"{context} has an empty id")
    effort = str(raw.get("effort", "medium")).lower()
    impact = str(raw.get("impact", "medium")).lower()
    if effort not in _VALID_EFFORT:
        raise FrameworkError(f"Question '{qid}' has invalid effort '{effort}'")
    if impact not in _VALID_IMPACT:
        raise FrameworkError(f"Question '{qid}' has invalid impact '{impact}'")
    try:
        weight = float(raw.get("weight", 1.0))
    except (TypeError, ValueError) as exc:
        raise FrameworkError(f"Question '{qid}' has a non-numeric weight") from exc
    if weight <= 0:
        raise FrameworkError(f"Question '{qid}' weight must be positive")
    return Question(
        id=qid,
        text=str(_require(raw, "text", f"Question '{qid}'")).strip(),
        weight=weight,
        effort=effort,
        impact=impact,
        recommendation=str(raw.get("recommendation", "")).strip(),
        reference=str(raw.get("reference", "")).strip(),
    )


def _parse_domain(raw: Any) -> Domain:
    did = str(_require(raw, "id", "Domain")).strip()
    if not did:
        raise FrameworkError("A domain has an empty id")
    try:
        weight = float(raw.get("weight", 1.0))
    except (TypeError, ValueError) as exc:
        raise FrameworkError(f"Domain '{did}' has a non-numeric weight") from exc
    if weight <= 0:
        raise FrameworkError(f"Domain '{did}' weight must be positive")
    questions_raw = _require(raw, "questions", f"Domain '{did}'")
    if not isinstance(questions_raw, list) or not questions_raw:
        raise FrameworkError(f"Domain '{did}' must have a non-empty list of questions")
    questions = [_parse_question(q, did) for q in questions_raw]
    return Domain(
        id=did,
        name=str(_require(raw, "name", f"Domain '{did}'")).strip(),
        description=str(raw.get("description", "")).strip(),
        weight=weight,
        questions=questions,
    )


def parse_framework(raw: Any) -> Framework:
    """Parse and validate a framework from a plain Python mapping."""
    if not isinstance(raw, dict):
        raise FrameworkError("Framework document must be a mapping at the top level")

    scale_raw = _require(raw, "maturity_scale", "Framework")
    if not isinstance(scale_raw, list) or len(scale_raw) < 2:
        raise FrameworkError("maturity_scale must be a list with at least two levels")
    scale = [
        MaturityLevel(
            level=int(_require(item, "level", "Maturity level")),
            label=str(_require(item, "label", "Maturity level")).strip(),
            description=str(item.get("description", "")).strip(),
        )
        for item in scale_raw
    ]

    domains_raw = _require(raw, "domains", "Framework")
    if not isinstance(domains_raw, list) or not domains_raw:
        raise FrameworkError("Framework must define a non-empty list of domains")
    domains = [_parse_domain(d) for d in domains_raw]

    all_ids = [q.id for d in domains for q in d.questions]
    duplicates = {qid for qid in all_ids if all_ids.count(qid) > 1}
    if duplicates:
        raise FrameworkError(f"Duplicate question ids found: {sorted(duplicates)}")

    try:
        gap_threshold = float(raw.get("gap_threshold_percent", 60))
    except (TypeError, ValueError) as exc:
        raise FrameworkError("gap_threshold_percent must be numeric") from exc
    if not 0 <= gap_threshold <= 100:
        raise FrameworkError("gap_threshold_percent must be between 0 and 100")

    return Framework(
        name=str(raw.get("name", "Digital Readiness Assessment")).strip(),
        version=str(raw.get("version", "0")).strip(),
        description=str(raw.get("description", "")).strip(),
        gap_threshold_percent=gap_threshold,
        maturity_scale=scale,
        domains=domains,
    )


def load_framework(path: Path | str = DEFAULT_FRAMEWORK_PATH) -> Framework:
    """Load the framework from a YAML file."""
    path = Path(path)
    if not path.exists():
        raise FrameworkError(f"Framework file not found: {path}")
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise FrameworkError(f"Could not parse YAML in {path}: {exc}") from exc
    return parse_framework(raw)

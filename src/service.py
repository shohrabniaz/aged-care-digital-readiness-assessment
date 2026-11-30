"""High-level facade that ties the framework, engine, and reporting together.

Both the CLI and the web app use this module so the assessment logic lives in
one place.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .engine import (
    AssessmentResult,
    ResponseError,
    load_responses,
    score,
    split_meta,
)
from .framework import DEFAULT_FRAMEWORK_PATH, Framework, load_framework
from .report import result_to_dict, result_to_markdown


class AssessmentService:
    """Load a framework once and run assessments against it."""

    def __init__(self, framework: Framework | None = None, framework_path: Path | str | None = None):
        if framework is not None:
            self.framework = framework
        else:
            self.framework = load_framework(framework_path or DEFAULT_FRAMEWORK_PATH)

    def blank_template(self) -> dict[str, Any]:
        """Return a blank responses template at the minimum maturity level."""
        return {
            "organisation": "",
            "assessor": "",
            "responses": {qid: self.framework.min_level for qid in self.framework.question_ids()},
        }

    def assess(self, responses: dict[str, Any], meta: dict[str, Any] | None = None) -> AssessmentResult:
        result = score(self.framework, responses)
        if meta:
            result.meta.update(meta)
        return result

    def assess_file(self, path: Path | str) -> AssessmentResult:
        raw = load_responses(path)
        responses, meta = split_meta(raw)
        return self.assess(responses, meta)

    def write_reports(self, result: AssessmentResult, out_dir: Path | str) -> dict[str, Path]:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        json_path = out_dir / "assessment_report.json"
        md_path = out_dir / "assessment_report.md"
        json_path.write_text(json.dumps(result_to_dict(result), indent=2), encoding="utf-8")
        md_path.write_text(result_to_markdown(result), encoding="utf-8")
        return {"json": json_path, "markdown": md_path}


__all__ = ["AssessmentService", "ResponseError"]

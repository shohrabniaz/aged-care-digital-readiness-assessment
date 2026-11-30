"""Lightweight end-to-end smoke test.

Also runnable directly (``python tests/test_smoke.py``) so the automation
scripts can confirm the pipeline works without pytest installed.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.engine import load_responses, score, split_meta  # noqa: E402
from src.framework import DEFAULT_SAMPLE_RESPONSES_PATH, load_framework  # noqa: E402


def test_sample_pipeline_runs():
    framework = load_framework()
    responses, meta = split_meta(load_responses(DEFAULT_SAMPLE_RESPONSES_PATH))
    result = score(framework, responses)
    assert isinstance(result.overall_percent, float)
    assert result.domain_scores
    assert result.roadmap


if __name__ == "__main__":
    test_sample_pipeline_runs()
    print("smoke_ok")

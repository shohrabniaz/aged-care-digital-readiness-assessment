import pytest

from src.framework import FrameworkError, load_framework, parse_framework


def test_bundled_framework_loads():
    fw = load_framework()
    assert fw.domains
    assert len(fw.question_ids()) == len(set(fw.question_ids()))
    assert fw.min_level == 0
    assert fw.max_level == 4


def test_domain_lookup():
    fw = load_framework()
    first_q = fw.questions[0]
    domain = fw.domain_for(first_q.id)
    assert any(q.id == first_q.id for q in domain.questions)


def test_rejects_duplicate_ids():
    raw = {
        "name": "t",
        "version": "1",
        "maturity_scale": [
            {"level": 0, "label": "a"},
            {"level": 1, "label": "b"},
        ],
        "domains": [
            {
                "id": "d1",
                "name": "D1",
                "questions": [
                    {"id": "Q1", "text": "a", "effort": "low", "impact": "low", "recommendation": "x"},
                    {"id": "Q1", "text": "b", "effort": "low", "impact": "low", "recommendation": "y"},
                ],
            }
        ],
    }
    with pytest.raises(FrameworkError):
        parse_framework(raw)


def test_rejects_invalid_effort():
    raw = {
        "name": "t",
        "version": "1",
        "maturity_scale": [{"level": 0, "label": "a"}, {"level": 1, "label": "b"}],
        "domains": [
            {
                "id": "d1",
                "name": "D1",
                "questions": [
                    {"id": "Q1", "text": "a", "effort": "sky-high", "impact": "low", "recommendation": "x"}
                ],
            }
        ],
    }
    with pytest.raises(FrameworkError):
        parse_framework(raw)

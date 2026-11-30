import pytest

from src.engine import (
    ResponseError,
    build_roadmap,
    load_responses,
    score,
    split_meta,
    validate_responses,
)
from src.framework import DEFAULT_SAMPLE_RESPONSES_PATH, load_framework


@pytest.fixture
def framework():
    return load_framework()


def _all_at(framework, level):
    return {qid: level for qid in framework.question_ids()}


def test_validate_missing_response(framework):
    responses = _all_at(framework, 2)
    responses.pop(framework.question_ids()[0])
    with pytest.raises(ResponseError, match="Missing response"):
        validate_responses(framework, responses)


def test_validate_out_of_range(framework):
    responses = _all_at(framework, 2)
    responses[framework.question_ids()[0]] = 99
    with pytest.raises(ResponseError, match="between"):
        validate_responses(framework, responses)


def test_validate_unknown_id(framework):
    responses = _all_at(framework, 2)
    responses["NOPE99"] = 1
    with pytest.raises(ResponseError, match="Unknown question"):
        validate_responses(framework, responses)


def test_validate_non_integer(framework):
    responses = _all_at(framework, 2)
    responses[framework.question_ids()[0]] = "abc"
    with pytest.raises(ResponseError, match="whole number"):
        validate_responses(framework, responses)


def test_full_marks_scores_100(framework):
    result = score(framework, _all_at(framework, framework.max_level))
    assert result.overall_percent == 100.0
    assert result.gaps == []
    assert all(item.priority == "maintenance" for item in result.roadmap) or result.roadmap == []


def test_zero_scores_0_and_flags_all_gaps(framework):
    result = score(framework, _all_at(framework, framework.min_level))
    assert result.overall_percent == 0.0
    assert len(result.gaps) == len(framework.domains)


def test_roadmap_orders_quick_wins_first(framework):
    result = score(framework, _all_at(framework, 0))
    priorities = [it.priority for it in result.roadmap]
    # buckets must appear in order: quick win, then strategic, then maintenance
    order = {"quick win": 0, "strategic": 1, "maintenance": 2}
    last = -1
    for p in priorities:
        assert order[p] >= last
        last = order[p]
    assert "quick win" in priorities


def test_maxed_items_excluded_from_roadmap(framework):
    responses = _all_at(framework, framework.max_level)
    first = framework.question_ids()[0]
    responses[first] = 0
    roadmap = build_roadmap(framework, responses)
    assert [it.question_id for it in roadmap] == [first]


def test_sample_file_is_synthetic_and_scores(framework):
    raw = load_responses(DEFAULT_SAMPLE_RESPONSES_PATH)
    responses, meta = split_meta(raw)
    result = score(framework, responses)
    result.meta.update(meta)
    assert 0 < result.overall_percent < 100
    assert "synthetic" in str(result.meta).lower()

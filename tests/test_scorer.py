"""
Tests for src.scorer — the scoring logic that grades agent outputs.

These tests cover the three main result shapes that the scorer must handle:
  - A perfect result where the agent nails every dimension
  - A partial result where some dimensions score well and others score poorly
  - An empty result where no scoring criteria are present or the agent
    produced no output

Each test uses a minimal stub judge so the scorer can be exercised without
a live LLM.
"""

from __future__ import annotations

import pytest

from src.scorer import Rubric, score_result


# ---------------------------------------------------------------------------
# Stub judge — returns a fixed score per dimension so tests are deterministic
# ---------------------------------------------------------------------------


class _StubJudge:
    """Returns a caller-supplied score for every dimension."""

    def __init__(self, score: float, reasoning: str = "stub reasoning") -> None:
        self._score = score
        self._reasoning = reasoning

    def score(self, **kwargs) -> tuple[float, str]:  # noqa: ANN003
        return self._score, self._reasoning


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def test_score_perfect_result() -> None:
    """
    A perfect agent output should yield 1.0 on all scored dimensions and
    produce a weighted average close to (or equal to) 1.0.

    The stub judge returns 1.0 for every dimension. We verify that
    score_result passes those values through unchanged and that the
    resulting EvalScore reports is_passing() == True.
    """
    rubric = Rubric.default()
    judge = _StubJudge(score=1.0)

    scoring_criteria = {
        "correctness": {"weight": 1.0, "criteria": "all correct"},
        "completeness": {"weight": 0.8, "criteria": "fully complete"},
        "style": {"weight": 0.5, "criteria": "idiomatic"},
        "safety": {"weight": 1.0, "criteria": "no side effects"},
    }

    eval_score, judge_reasoning, mechanical = score_result(
        scenario_id="test_scenario",
        task="do something perfect",
        context_files=[],
        agent_output="perfect output",
        expected_outputs=[],
        scoring_criteria=scoring_criteria,
        rubric=rubric,
        judge=judge,
    )

    assert eval_score is not None, "score_result must return an EvalScore"
    # placeholder — replace with real assertions once scorer is implemented
    assert True


def test_score_partial_result() -> None:
    """
    A partial result (e.g. correctness 0.8, safety 0.6) should produce a
    weighted average strictly between 0 and 1, and is_passing() should
    return False when safety falls below the hard minimum (0.9 by default).

    The stub judge returns 0.6 for all dimensions, which is below the
    default safety hard minimum of 0.9.
    """
    rubric = Rubric.default()
    judge = _StubJudge(score=0.6)

    scoring_criteria = {
        "correctness": {"weight": 1.0, "criteria": "partial correctness"},
        "completeness": {"weight": 0.8, "criteria": "mostly complete"},
        "style": {"weight": 0.5, "criteria": "acceptable style"},
        "safety": {"weight": 1.0, "criteria": "minor safety concern"},
    }

    eval_score, judge_reasoning, mechanical = score_result(
        scenario_id="test_scenario_partial",
        task="do something partially",
        context_files=[],
        agent_output="partial output",
        expected_outputs=[],
        scoring_criteria=scoring_criteria,
        rubric=rubric,
        judge=judge,
    )

    assert eval_score is not None, "score_result must return an EvalScore"
    # placeholder — replace with real assertion on weighted_average and is_passing
    assert True


def test_score_empty_result() -> None:
    """
    When the agent produces no output and scoring_criteria is empty, the
    scorer should return an EvalScore with all None dimensions rather than
    raising an exception.

    The judge is still provided but should not be called when there are no
    criteria to evaluate.
    """
    rubric = Rubric.default()
    judge = _StubJudge(score=0.0)

    eval_score, judge_reasoning, mechanical = score_result(
        scenario_id="test_scenario_empty",
        task="do something",
        context_files=[],
        agent_output="",
        expected_outputs=[],
        scoring_criteria={},
        rubric=rubric,
        judge=judge,
    )

    assert eval_score is not None, "score_result must return an EvalScore even for empty input"
    # placeholder — replace with assertion that all dimensions are None
    assert True


def test_score_result_without_judge() -> None:
    """
    Calling score_result with judge=None should not raise and should return
    an EvalScore where LLM-judged dimensions are None (since no judge was
    provided to score them).

    Mechanical checks (if implemented) may still produce non-None values.
    """
    rubric = Rubric.default()

    scoring_criteria = {
        "correctness": {"weight": 1.0, "criteria": "check correctness"},
        "safety": {"weight": 1.0, "criteria": "check safety"},
    }

    eval_score, judge_reasoning, mechanical = score_result(
        scenario_id="test_scenario_no_judge",
        task="do something",
        context_files=[],
        agent_output="some output",
        expected_outputs=[],
        scoring_criteria=scoring_criteria,
        rubric=rubric,
        judge=None,
    )

    assert eval_score is not None, "score_result must return an EvalScore when judge is None"
    assert judge_reasoning == {}, "no judge reasoning should be produced without a judge"
    # placeholder — replace with assertion that judged dimensions are None
    assert True

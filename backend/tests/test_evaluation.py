"""Tests for evaluation engine."""

from unittest.mock import AsyncMock, patch

import pytest


class TestEvaluationEngine:
    """AI evaluation engine tests."""

    @staticmethod
    def _coding_q():
        from types import SimpleNamespace

        from app.models.question import TestCase
        return SimpleNamespace(
            id="q1", type="coding", title="Sum", description="", constraints="", points=10,
            sample_input="", sample_output="",
            test_cases=[TestCase(input="1 2", expected_output="3"), TestCase(input="5 7", expected_output="12", hidden=True)],
        )

    @pytest.mark.asyncio
    @pytest.mark.unit
    async def test_evaluate_coding_accepted(self):
        """Correct code passes every test case, hidden ones included."""
        from services.eval_engine import evaluate_coding
        with patch("services.eval_engine.llm_review", new_callable=AsyncMock, return_value={}):
            r = await evaluate_coding(self._coding_q(), "a,b=map(int,input().split())\nprint(a+b)", "python")
        assert r["score"] == 100
        assert r["verdict"] == "correct"
        assert r["passed"] == r["total"] == 2

    @pytest.mark.asyncio
    @pytest.mark.unit
    async def test_evaluate_coding_partial_and_empty(self):
        """Partially-correct code is scored proportionally; empty code is not attempted."""
        from services.eval_engine import evaluate_coding
        with patch("services.eval_engine.llm_review", new_callable=AsyncMock, return_value={}):
            r = await evaluate_coding(self._coding_q(), "print(3)", "python")
            assert r["score"] == 50 and r["verdict"] == "partially_correct"
            empty = await evaluate_coding(self._coding_q(), "", "python")
        assert empty["score"] == 0
        assert empty["verdict"] == "not_attempted"

    @pytest.mark.asyncio
    @pytest.mark.unit
    async def test_evaluate_mcq_correct(self):
        """MCQ evaluation returns 100 for correct answer."""
        from services.eval_engine import evaluate_mcq

        question = AsyncMock()
        question.correct_answer = "42"
        result = evaluate_mcq(question, "42")
        assert result["score"] == 100
        assert result["verdict"] == "correct"

    @pytest.mark.asyncio
    @pytest.mark.unit
    async def test_evaluate_mcq_wrong(self):
        """MCQ evaluation returns 0 for wrong answer."""
        from services.eval_engine import evaluate_mcq

        question = AsyncMock()
        question.correct_answer = "42"
        result = evaluate_mcq(question, "wrong")
        assert result["score"] == 0
        assert result["verdict"] == "wrong"

    @pytest.mark.asyncio
    @pytest.mark.unit
    async def test_evaluate_mcq_no_answer(self):
        """MCQ evaluation returns 0 when no correct answer set."""
        from services.eval_engine import evaluate_mcq

        question = AsyncMock()
        question.correct_answer = None
        result = evaluate_mcq(question, "42")
        assert result["score"] == 0
        assert "no_correct_answer" in result["verdict"]

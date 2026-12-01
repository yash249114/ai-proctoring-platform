"""Question serializers — candidate views never expose hidden tests or answers."""

from __future__ import annotations

from app.models.question import Question


def effective_test_cases(q: Question) -> list[dict]:
    """All test cases, falling back to the sample I/O pair when none were authored."""
    cases = [tc.model_dump() for tc in (q.test_cases or [])]
    if not cases and q.sample_output:
        cases = [{"input": q.sample_input or "", "expected_output": q.sample_output, "hidden": False}]
    return cases


def candidate_view(q: Question) -> dict:
    cases = effective_test_cases(q)
    return {
        "id": str(q.id), "type": q.type, "title": q.title,
        "description": q.description, "constraints": q.constraints,
        "sample_input": q.sample_input, "sample_output": q.sample_output,
        "options": q.options, "image_url": q.image_url,
        "difficulty": q.difficulty, "points": q.points,
        "test_cases": [c for c in cases if not c["hidden"]],
        "hidden_test_count": sum(1 for c in cases if c["hidden"]),
    }


def owner_view(q: Question) -> dict:
    return {
        "id": str(q.id), "type": q.type, "title": q.title,
        "description": q.description, "constraints": q.constraints,
        "sample_input": q.sample_input, "sample_output": q.sample_output,
        "explanation": q.explanation, "options": q.options,
        "correct_answer": q.correct_answer, "image_url": q.image_url,
        "difficulty": q.difficulty, "tags": q.tags, "points": q.points,
        "source_url": q.source_url,
        "test_cases": [tc.model_dump() for tc in (q.test_cases or [])],
        "created_at": q.created_at.isoformat() if q.created_at else None,
    }

"""Code execution router — run with custom input, or judge against a question's test cases."""

from __future__ import annotations

import logging
from typing import Optional

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.config import settings
from app.core.dependencies import AnyAuthenticated
from app.core.exceptions import BadRequestError, ForbiddenError, NotFoundError
from app.models.assessment import Assessment
from app.models.question import Question
from app.models.session import ExamSession
from app.services import judge
from app.services.question_view import effective_test_cases

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Execution"])

MAX_CODE = 64 * 1024


class ExecuteRequest(BaseModel):
    language: str
    code: str = Field(max_length=MAX_CODE)
    stdin: str = ""


class TestCaseIn(BaseModel):
    input: str = ""
    expected_output: str = ""
    hidden: bool = False


class JudgeRequest(BaseModel):
    language: str
    code: str = Field(max_length=MAX_CODE)
    question_id: Optional[str] = None
    session_id: Optional[str] = None
    test_cases: Optional[list[TestCaseIn]] = None


def _guard(language: str) -> str:
    if not settings.EXECUTION_ENABLED:
        raise BadRequestError("Code execution is disabled")
    lang = judge.normalize_language(language)
    if lang not in judge.LANGUAGES:
        raise BadRequestError(f"Unsupported language: {language}. Supported: {', '.join(judge.LANGUAGES)}")
    return lang


@router.get("/execute/languages")
async def languages():
    return {"languages": list(judge.LANGUAGES), "timeout_seconds": settings.EXECUTION_TIMEOUT_SECONDS,
            "memory_mb": settings.EXECUTION_MAX_MEMORY_MB}


@router.post("/execute")
async def execute_code(body: ExecuteRequest, payload: AnyAuthenticated):
    lang = _guard(body.language)
    return await judge.run_code(lang, body.code, body.stdin)


async def _load_question(question_id: str, session_id: Optional[str], payload: dict) -> Question:
    try:
        q = await Question.get(ObjectId(question_id))
    except (InvalidId, TypeError):
        q = None
    if not q:
        raise NotFoundError("Question", question_id)
    role = payload.get("role")
    if role == "company":
        if q.company_id != payload.get("company_id"):
            raise ForbiddenError("Not your question")
    elif role == "student":
        session = await ExamSession.find_one(ExamSession.session_id == session_id) if session_id else None
        if not session or session.student_id != payload.get("student_id"):
            raise ForbiddenError("Invalid exam session")
        assessment = await Assessment.get(ObjectId(session.assessment_id))
        if not assessment or question_id not in assessment.question_ids:
            raise ForbiddenError("Question not part of this exam")
    return q


@router.post("/execute/run")
async def run_tests(body: JudgeRequest, payload: AnyAuthenticated):
    """Run against visible test cases (candidates) or supplied cases (authors)."""
    lang = _guard(body.language)
    if body.question_id:
        q = await _load_question(body.question_id, body.session_id, payload)
        cases = [c for c in effective_test_cases(q) if not c["hidden"]]
    elif body.test_cases is not None and payload.get("role") in ("company", "albus"):
        cases = [c.model_dump() for c in body.test_cases]
    else:
        raise BadRequestError("question_id is required")
    if not cases:
        raise BadRequestError("This question has no visible test cases. Use custom input instead.")
    result = await judge.judge(lang, body.code, cases, reveal_hidden=payload.get("role") != "student")
    return result.to_dict()

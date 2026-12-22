"""Question v1 router — CRUD with image upload via storage."""

from __future__ import annotations

import json
import logging
import uuid
from typing import Optional

from bson import ObjectId
from fastapi import APIRouter, File, Form, UploadFile

from app.core.dependencies import CompanyAccess
from app.core.exceptions import NotFoundError
from app.core.exceptions import BadRequestError
from app.models.question import Question, TestCase
from app.services.question_view import owner_view
from app.storage.base import storage


def _parse_test_cases(raw: Optional[str]) -> list[TestCase]:
    if not raw:
        return []
    try:
        data = json.loads(raw)
        return [TestCase(**tc) for tc in data if isinstance(tc, dict)]
    except Exception as e:  # noqa: BLE001
        raise BadRequestError(f"Invalid test_cases JSON: {e}") from e

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Question"])

IMAGE_TYPES = ("png", "jpg", "jpeg", "gif", "webp")


@router.post("/questions/create")
async def create_question(
    payload: CompanyAccess,
    type: str = Form("coding"),
    title: str = Form(""),
    description: str = Form(""),
    constraints: Optional[str] = Form(None),
    sample_input: Optional[str] = Form(None),
    sample_output: Optional[str] = Form(None),
    explanation: Optional[str] = Form(None),
    options: Optional[str] = Form(None),
    correct_answer: Optional[str] = Form(None),
    difficulty: str = Form("medium"),
    tags: str = Form(""),
    source_url: Optional[str] = Form(None),
    test_cases: Optional[str] = Form(None),
    points: int = Form(10),
    image: Optional[UploadFile] = File(None),
):
    company_id = payload.get("company_id")
    image_url = None
    if image and image.filename:
        ext = image.filename.rsplit(".", 1)[-1].lower() if "." in image.filename else "jpg"
        if ext not in IMAGE_TYPES:
            raise BadRequestError(f"Upload an image ({', '.join(IMAGE_TYPES)})")
        fname = f"{uuid.uuid4()}.{ext}"
        content = await image.read()
        image_url = await storage.save(content, fname, subdir="questions")
    parsed_options = None
    if options:
        try:
            parsed_options = json.loads(options)
        except Exception:
            parsed_options = [o.strip() for o in options.split(",") if o.strip()]
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    question = Question(
        company_id=company_id, type=type, title=title,
        description=description, constraints=constraints,
        sample_input=sample_input, sample_output=sample_output,
        explanation=explanation, options=parsed_options,
        correct_answer=correct_answer, image_url=image_url,
        difficulty=difficulty, tags=tag_list, source_url=source_url,
        test_cases=_parse_test_cases(test_cases), points=max(1, points),
    )
    await question.insert()
    return {"question_id": str(question.id), "message": "Question created"}


@router.get("/company/questions")
async def list_questions(payload: CompanyAccess):
    company_id = payload.get("company_id")
    questions = await Question.find(Question.company_id == company_id).sort(-Question.created_at).to_list()
    return [
        {
            "id": str(q.id), "type": q.type, "title": q.title,
            "description": q.description[:200] if q.description else "",
            "difficulty": q.difficulty, "tags": q.tags,
            "image_url": q.image_url, "options": q.options,
            "points": q.points, "test_case_count": len(q.test_cases or []),
            "created_at": q.created_at.isoformat() if q.created_at else None,
        }
        for q in questions
    ]


@router.get("/questions/{question_id}")
async def get_question(question_id: str, payload: CompanyAccess):
    company_id = payload.get("company_id")
    question = await Question.get(ObjectId(question_id))
    if not question or question.company_id != company_id:
        raise NotFoundError("Question", question_id)
    return owner_view(question)


@router.put("/questions/{question_id}")
async def update_question(question_id: str, payload: CompanyAccess,
                          title: Optional[str] = Form(None),
                          description: Optional[str] = Form(None),
                          difficulty: Optional[str] = Form(None),
                          tags: Optional[str] = Form(None),
                          correct_answer: Optional[str] = Form(None),
                          test_cases: Optional[str] = Form(None),
                          points: Optional[int] = Form(None)):
    company_id = payload.get("company_id")
    question = await Question.get(ObjectId(question_id))
    if not question or question.company_id != company_id:
        raise NotFoundError("Question", question_id)
    if title is not None:
        question.title = title
    if description is not None:
        question.description = description
    if difficulty is not None:
        question.difficulty = difficulty
    if tags is not None:
        question.tags = [t.strip() for t in tags.split(",") if t.strip()]
    if correct_answer is not None:
        question.correct_answer = correct_answer
    if test_cases is not None:
        question.test_cases = _parse_test_cases(test_cases)
    if points is not None:
        question.points = max(1, points)
    await question.save()
    return {"message": "Question updated"}


@router.delete("/questions/{question_id}")
async def delete_question(question_id: str, payload: CompanyAccess):
    company_id = payload.get("company_id")
    question = await Question.get(ObjectId(question_id))
    if not question or question.company_id != company_id:
        raise NotFoundError("Question", question_id)
    await question.delete()
    return {"message": "Question deleted"}

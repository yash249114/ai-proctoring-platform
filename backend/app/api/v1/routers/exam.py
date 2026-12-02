"""Exam v1 router — start, resume, submit, results, disqualify."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, BackgroundTasks

from app.core.dependencies import CompanyAccess, StudentAccess
from app.core.exceptions import BadRequestError, ForbiddenError, NotFoundError
from app.models.assessment import Assessment
from app.models.question import Question
from app.models.session import ExamSession
from app.models.student import Student
from app.models.submission import Submission
from app.schemas.exam import DisqualifyRequest, StartExamRequest, SubmitExamRequest
from app.services.question_view import candidate_view
from services.eval_engine import evaluate_submission

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Exam"])


async def _questions(assessment: Assessment) -> list[Question]:
    out = []
    for qid in assessment.question_ids:
        try:
            q = await Question.get(ObjectId(qid))
        except Exception:  # noqa: BLE001
            q = None
        if q:
            out.append(q)
    return out


def _elapsed_seconds(session: ExamSession) -> int:
    start = session.start_time if session.start_time.tzinfo else session.start_time.replace(tzinfo=timezone.utc)
    return int((datetime.now(timezone.utc) - start).total_seconds())


async def _session_payload(session: ExamSession, assessment: Assessment) -> dict:
    questions = await _questions(assessment)
    remaining = max(0, assessment.duration_minutes * 60 - _elapsed_seconds(session))
    return {
        "session_id": session.session_id,
        "assessment_id": str(assessment.id),
        "assessment_title": assessment.title,
        "duration_minutes": assessment.duration_minutes,
        "remaining_seconds": remaining,
        "status": session.status,
        "questions": [candidate_view(q) for q in questions],
        "answers": session.answers,
        "languages": session.languages,
    }


async def _own_session(session_id: str, payload: dict) -> ExamSession:
    session = await ExamSession.find_one(ExamSession.session_id == session_id)
    if not session:
        raise NotFoundError("Session", session_id)
    if session.student_id != payload.get("student_id"):
        raise ForbiddenError("Not your session")
    return session


@router.post("/exam/start")
async def start_exam(body: StartExamRequest, payload: StudentAccess):
    student_id = payload.get("student_id")
    try:
        assessment = await Assessment.get(ObjectId(body.assessment_id))
    except Exception:  # noqa: BLE001
        assessment = None
    if not assessment:
        raise NotFoundError("Assessment", body.assessment_id)
    try:
        student = await Student.get(student_id) if student_id else None
    except Exception:  # noqa: BLE001
        student = None
    if not student or body.assessment_id not in student.assigned_assessments:
        raise ForbiddenError("Assessment not assigned to you")
    if assessment.status != "active":
        raise BadRequestError("This assessment is not open yet")

    previous = await ExamSession.find_one(
        ExamSession.student_id == student_id,
        ExamSession.assessment_id == body.assessment_id,
    )
    if previous and previous.status != "active":
        raise BadRequestError("You have already completed this assessment")
    if previous:
        return await _session_payload(previous, assessment)

    session = ExamSession(
        session_id=str(uuid.uuid4()), student_id=student_id,
        assessment_id=body.assessment_id, company_id=assessment.company_id,
        start_time=datetime.now(timezone.utc),
    )
    await session.insert()
    return await _session_payload(session, assessment)


@router.get("/exam/session/{session_id}")
async def get_session(session_id: str, payload: StudentAccess):
    session = await _own_session(session_id, payload)
    if session.status != "active":
        raise BadRequestError("This exam session has ended")
    assessment = await Assessment.get(ObjectId(session.assessment_id))
    if not assessment:
        raise NotFoundError("Assessment", session.assessment_id)
    return await _session_payload(session, assessment)


@router.post("/exam/submit")
async def submit_exam(body: SubmitExamRequest, background_tasks: BackgroundTasks, payload: StudentAccess):
    session = await _own_session(body.session_id, payload)
    if session.status == "submitted":
        raise BadRequestError("Session already submitted")
    if await Submission.find_one(Submission.session_id == body.session_id):
        raise BadRequestError("Session already evaluated")
    answers = {**session.answers, **body.answers}
    languages = {**session.languages, **body.languages}
    session.answers = answers
    session.languages = languages
    if session.status == "active":
        session.status = "submitted"
    session.end_time = session.end_time or datetime.now(timezone.utc)
    await session.save()
    assessment = await Assessment.get(ObjectId(session.assessment_id))
    questions = await _questions(assessment) if assessment else []
    background_tasks.add_task(evaluate_submission, body.session_id, answers, questions, languages)
    return {"message": "Exam submitted. Evaluation in progress.", "session_id": body.session_id}


@router.get("/exam/results/{session_id}")
async def get_results(session_id: str, payload: StudentAccess):
    session = await _own_session(session_id, payload)
    assessment = await Assessment.get(ObjectId(session.assessment_id))
    submission = await Submission.find_one(Submission.session_id == session_id)
    questions = await _questions(assessment) if assessment else []
    base = {
        "session_id": session_id,
        "assessment_title": assessment.title if assessment else "",
        "status": session.status,
        "disqualified": session.disqualified,
        "disqualify_reason": session.disqualify_reason,
        "question_count": len(questions),
    }
    if not submission:
        return {**base, "evaluated": False}
    return {
        **base,
        "evaluated": True,
        "total_score": submission.total_score,
        "time_taken_minutes": submission.time_taken_minutes,
        "submitted_at": submission.submitted_at.isoformat(),
        "proctoring_summary": submission.proctoring_summary,
        "questions": [
            {"id": str(q.id), "title": q.title, "type": q.type, "difficulty": q.difficulty,
             **submission.per_question_scores.get(str(q.id), {"score": 0, "verdict": "not_attempted"})}
            for q in questions
        ],
    }


@router.post("/exam/disqualify")
async def disqualify_student(body: DisqualifyRequest, payload: CompanyAccess):
    session = await ExamSession.find_one(ExamSession.session_id == body.session_id)
    if not session or session.company_id != payload.get("company_id"):
        raise NotFoundError("Session", body.session_id)
    session.disqualified = True
    session.disqualify_reason = body.reason
    session.status = "disqualified"
    session.end_time = datetime.now(timezone.utc)
    await session.save()
    logger.warning("Session %s disqualified: %s", body.session_id, body.reason)
    return {"message": "Student disqualified", "reason": body.reason}

"""Evaluation engine — coding answers are judged against test cases; MCQs by exact match.

The LLM (OpenRouter) is optional: it only adds complexity estimates and hints, or grades
coding questions that have no test cases at all.
"""

import json
import logging
from datetime import datetime, timezone

from app.services import judge
from app.services.question_view import effective_test_cases
from config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, OPENROUTER_MODEL
from models.question import Question
from models.session import ExamSession
from models.submission import Submission
from services.ws_manager import manager

logger = logging.getLogger(__name__)

client = None


def _get_client():
    global client
    if client is None and OPENROUTER_API_KEY:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=OPENROUTER_API_KEY, base_url=OPENROUTER_BASE_URL)
    return client


def _parse_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
        if text.startswith("json"):
            text = text[4:].strip()
    return json.loads(text)


async def llm_review(question: Question, answer: str, judged: dict | None) -> dict:
    """Ask the LLM for complexity + hints. Returns {} when unavailable."""
    llm = _get_client()
    if not llm or not OPENROUTER_API_KEY:
        return {}
    summary = f"Passed {judged['passed']}/{judged['total']} test cases ({judged['status']})." if judged else "No test cases."
    prompt = f"""You are a coding evaluator.

Problem: {question.title}
Description: {question.description}
Constraints: {question.constraints or 'None'}
Judge result: {summary}

Student's Code:
```
{answer}
```

Return ONLY a JSON object with:
- "score": integer 0-100 (your estimate of correctness)
- "time_complexity": e.g. "O(n)"
- "space_complexity": e.g. "O(1)"
- "hints": 1-2 sentences of constructive feedback"""
    try:
        response = await llm.chat.completions.create(
            model=OPENROUTER_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=400,
        )
        return _parse_json(response.choices[0].message.content)
    except Exception as e:  # noqa: BLE001
        logger.warning("LLM review failed: %s", e)
        return {}


async def evaluate_coding(question: Question, answer: str, language: str = "python") -> dict:
    cases = effective_test_cases(question)
    if not answer or not answer.strip():
        return {"score": 0, "verdict": "not_attempted", "passed": 0, "total": len(cases), "language": language}

    if cases:
        try:
            judged = (await judge.judge(language, answer, cases)).to_dict()
        except ValueError as e:
            return {"score": 0, "verdict": "unsupported_language", "hints": str(e), "passed": 0, "total": len(cases)}
        review = await llm_review(question, answer, judged)
        return {
            "score": judged["score"],
            "verdict": "correct" if judged["status"] == judge.ACCEPTED else (
                "partially_correct" if judged["passed"] else judged["status"]),
            "status": judged["status"],
            "passed": judged["passed"],
            "total": judged["total"],
            "compile_output": judged["compile_output"],
            "cases": [
                {"index": c["index"], "status": c["status"], "passed": c["passed"],
                 "time_ms": c["time_ms"], "hidden": c["hidden"]}
                for c in judged["cases"]
            ],
            "language": language,
            "time_complexity": review.get("time_complexity", "N/A"),
            "space_complexity": review.get("space_complexity", "N/A"),
            "hints": review.get("hints", ""),
        }

    review = await llm_review(question, answer, None)
    if not review:
        return {"score": 0, "verdict": "not_evaluated", "hints": "No test cases configured and AI review unavailable.",
                "passed": 0, "total": 0, "language": language}
    return {
        "score": int(review.get("score", 0)),
        "verdict": "ai_graded",
        "passed": 0, "total": 0, "language": language,
        "time_complexity": review.get("time_complexity", "N/A"),
        "space_complexity": review.get("space_complexity", "N/A"),
        "hints": review.get("hints", ""),
    }


def evaluate_mcq(question: Question, answer: str) -> dict:
    """Compare MCQ answer to correct answer. Returns 0 or 100."""
    if not question.correct_answer:
        return {"score": 0, "verdict": "no_correct_answer_set"}
    if not answer:
        return {"score": 0, "verdict": "not_attempted"}
    given = answer.strip().lower()
    correct = question.correct_answer.strip().lower()
    # Accept either the option text or its letter (A/B/C/D)
    if question.options and len(correct) == 1 and correct.isalpha():
        idx = ord(correct) - 97
        if 0 <= idx < len(question.options):
            correct_text = question.options[idx].strip().lower()
            is_correct = given in (correct, correct_text)
        else:
            is_correct = given == correct
    else:
        is_correct = given == correct
    return {
        "score": 100 if is_correct else 0,
        "verdict": "correct" if is_correct else "wrong",
    }


async def evaluate_submission(session_id: str, answers: dict, questions: list[Question], languages: dict | None = None):
    """Evaluate all answers for a session and create a Submission record."""
    languages = languages or {}
    per_question_scores = {}
    earned = 0.0
    possible = 0.0

    for q in questions:
        qid = str(q.id)
        answer = answers.get(qid, "")
        try:
            if q.type == "coding":
                result = await evaluate_coding(q, answer, languages.get(qid, "python"))
            else:
                result = evaluate_mcq(q, answer)
        except Exception as e:  # noqa: BLE001
            logger.exception("Evaluation failed for %s", qid)
            result = {"score": 0, "verdict": "evaluation_error", "hints": str(e)}
        result["title"] = q.title
        result["type"] = q.type
        result["points"] = q.points
        per_question_scores[qid] = result
        earned += result.get("score", 0) * q.points / 100
        possible += q.points

    total_score = round(100 * earned / possible, 2) if possible else 0.0

    session = await ExamSession.find_one(ExamSession.session_id == session_id)
    if not session:
        logger.error("Session %s not found for submission", session_id)
        return

    tab_switches = sum(1 for e in session.proctor_log if e.get("event") == "tab_switch")
    phone_detected = sum(1 for e in session.proctor_log if e.get("event") == "phone_detected")
    away_count = sum(1 for e in session.proctor_log if e.get("event") == "face_away")

    time_taken = 0
    if session.end_time and session.start_time:
        start = session.start_time if session.start_time.tzinfo else session.start_time.replace(tzinfo=timezone.utc)
        end = session.end_time if session.end_time.tzinfo else session.end_time.replace(tzinfo=timezone.utc)
        time_taken = max(0, int((end - start).total_seconds() / 60))

    existing = await Submission.find_one(Submission.session_id == session_id)
    submission = existing or Submission(
        session_id=session_id,
        student_id=session.student_id,
        assessment_id=session.assessment_id,
        company_id=session.company_id,
    )
    submission.submitted_at = datetime.now(timezone.utc)
    submission.total_score = total_score
    submission.per_question_scores = per_question_scores
    submission.time_taken_minutes = time_taken
    submission.proctoring_summary = {
        "total_violations": session.violation_count,
        "tab_switches": tab_switches,
        "phone_detected": phone_detected,
        "away_count": away_count,
        "disqualified": session.disqualified,
        "disqualify_reason": session.disqualify_reason,
    }
    await submission.save()

    session.ai_feedback = per_question_scores
    await session.save()

    await manager.send_json(session_id, {
        "type": "evaluation_complete",
        "total_score": total_score,
        "per_question_scores": {k: v.get("score", 0) for k, v in per_question_scores.items()},
    })

    logger.info("Evaluation complete for session %s — score %.2f", session_id, total_score)

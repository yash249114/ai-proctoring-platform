"""Background task definitions using asyncio + APScheduler."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.models.session import ExamSession

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


async def auto_submit_expired_sessions() -> None:
    """Auto-submit and evaluate sessions that ran past their assessment duration (+2 min grace)."""
    from bson import ObjectId

    from app.models.assessment import Assessment
    from app.models.question import Question
    from services.eval_engine import evaluate_submission

    now = datetime.now(timezone.utc)
    for session in await ExamSession.find(ExamSession.status == "active").to_list():
        try:
            assessment = await Assessment.get(ObjectId(session.assessment_id))
            limit_min = (assessment.duration_minutes if assessment else 60) + 2
            start = session.start_time if session.start_time.tzinfo else session.start_time.replace(tzinfo=timezone.utc)
            if (now - start).total_seconds() / 60 <= limit_min:
                continue
            session.status = "submitted"
            session.end_time = now
            session.auto_submitted = True
            await session.save()
            questions = []
            for qid in (assessment.question_ids if assessment else []):
                q = await Question.get(ObjectId(qid))
                if q:
                    questions.append(q)
            await evaluate_submission(session.session_id, session.answers, questions, session.languages)
            logger.info("Auto-submitted session %s", session.session_id)
        except Exception:  # noqa: BLE001
            logger.exception("Auto-submit failed for %s", session.session_id)


def start_scheduler() -> None:
    scheduler.add_job(
        auto_submit_expired_sessions,
        IntervalTrigger(minutes=1),
        id="auto_submit_expired",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Background scheduler started")


def stop_scheduler() -> None:
    scheduler.shutdown(wait=False)
    logger.info("Background scheduler stopped")

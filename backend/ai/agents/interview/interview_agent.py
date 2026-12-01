"""AI Interview Coach — technical interview preparation and simulation.

Generates role-appropriate questions, evaluates responses,
provides detailed feedback with scoring rubrics.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ai.core.config import ai_config
from ai.core.types import TaskType
from ai.core.prompts import PromptLibrary
from ai.llm.router import llm_router
from ai.rag.embeddings import embedding_service
from ai.rag.qdrant_store import qdrant_store
from ai.core.utils import generate_record_id
from ai.observability.metrics import metrics

logger = logging.getLogger(__name__)


class InterviewAgent:
    """AI interview coach for technical interview preparation.

    Capabilities:
    - Generate role-specific interview questions
    - Evaluate responses with detailed rubrics
    - Track interview session progress
    - Provide hiring recommendations
    """

    async def generate_question(
        self,
        target_role: str,
        experience_level: str = "mid",
        strong_areas: Optional[List[str]] = None,
        areas_to_assess: Optional[List[str]] = None,
        previous_questions: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Generate an interview question tailored to the candidate.

        Args:
            target_role: Target job role (e.g., "Backend Engineer").
            experience_level: junior / mid / senior / staff.
            strong_areas: Areas the candidate is strong in.
            areas_to_assess: Specific skills to test.
            previous_questions: Questions already asked (to avoid repetition).

        Returns:
            Dict with question, category, difficulty, evaluation criteria.
        """
        result = await llm_router.complete_with_prompt(
            task=TaskType.INTERVIEW,
            prompt_name="interview_question",
            target_role=target_role,
            experience_level=experience_level,
            strong_areas=", ".join(strong_areas or []),
            areas_to_assess=", ".join(areas_to_assess or []),
            previous_questions=", ".join(previous_questions or []),
        )

        metrics.increment("interview.generate_question")
        return result

    async def evaluate_response(
        self,
        question: str,
        response: str,
        evaluation_criteria: str,
        duration_min: int = 5,
    ) -> Dict[str, Any]:
        """Evaluate a candidate's interview response.

        Args:
            question: The interview question asked.
            response: Candidate's response.
            evaluation_criteria: What to evaluate against.
            duration_min: How long the response took.

        Returns:
            Dict with scores, feedback, hire recommendation.
        """
        result = await llm_router.complete_with_prompt(
            task=TaskType.INTERVIEW,
            prompt_name="interview_feedback",
            question=question,
            response=response,
            evaluation_criteria=evaluation_criteria,
            duration_min=str(duration_min),
        )

        metrics.increment("interview.evaluate_response")
        return result

    async def start_session(
        self,
        student_id: str,
        target_role: str,
        experience_level: str = "mid",
        areas_to_assess: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Start a mock interview session.

        Returns:
            Session metadata with first question.
        """
        session_id = generate_record_id("interview", student_id)

        question_result = await self.generate_question(
            target_role=target_role,
            experience_level=experience_level,
            areas_to_assess=areas_to_assess,
        )

        session = {
            "session_id": session_id,
            "student_id": student_id,
            "target_role": target_role,
            "experience_level": experience_level,
            "questions_asked": [],
            "current_question": question_result.get("question", ""),
            "current_criteria": question_result.get("evaluation_criteria", {}),
            "scores": [],
            "status": "active",
        }

        # Store session
        from ai.core.config import ai_config
        if qdrant_store.is_available:
            embedding = None  # Will be set when session ends
            await qdrant_store.upsert(
                "interview_sessions",
                session_id,
                [0.0] * ai_config.embedding_dimension,  # Placeholder
                session,
            )

        metrics.increment("interview.start_session")
        return session

    async def submit_answer(
        self,
        session_id: str,
        response: str,
        duration_min: int = 5,
    ) -> Dict[str, Any]:
        """Submit an answer and get the next question.

        Args:
            session_id: Interview session ID.
            response: Candidate's response.
            duration_min: Response duration.

        Returns:
            Dict with evaluation and next question.
        """
        results = await qdrant_store.retrieve("interview_sessions", [session_id])
        if not results:
            return {"error": "Session not found"}

        session = dict(results[0].get("payload", {}))
        current_question = session.get("current_question", "")
        criteria = session.get("current_criteria", {})

        evaluation = await self.evaluate_response(
            question=current_question,
            response=response,
            evaluation_criteria=str(criteria),
            duration_min=duration_min,
        )

        session["questions_asked"].append(current_question)
        session["scores"].append(evaluation.get("score", 0))
        session["evaluations"] = session.get("evaluations", [])
        session["evaluations"].append({
            "question": current_question,
            "response": response,
            "score": evaluation.get("score", 0),
            "technical_score": evaluation.get("technical_score", 0),
            "communication_score": evaluation.get("communication_score", 0),
            "problem_solving_score": evaluation.get("problem_solving_score", 0),
            "feedback": evaluation.get("feedback", ""),
            "duration_min": duration_min,
        })

        next_question = await self.generate_question(
            target_role=session.get("target_role", ""),
            experience_level=session.get("experience_level", "mid"),
            previous_questions=session.get("questions_asked", []),
        )

        session["current_question"] = next_question.get("question", "")
        session["current_criteria"] = next_question.get("evaluation_criteria", {})

        if qdrant_store.is_available:
            await qdrant_store.set_payload(
                "interview_sessions",
                session_id,
                session,
            )

        metrics.increment("interview.submit_answer")
        return {
            "evaluation": evaluation,
            "next_question": next_question,
            "session_progress": {
                "questions_asked": len(session["questions_asked"]),
                "average_score": round(
                    sum(session["scores"]) / len(session["scores"]), 1
                ) if session["scores"] else 0,
            },
        }

    async def end_session(
        self,
        session_id: str,
        interviewee_name: str = "",
    ) -> Dict[str, Any]:
        """End an interview session and generate a final report.

        Args:
            session_id: Interview session ID.
            interviewee_name: Optional name for report.

        Returns:
            Final report with aggregated scores and recommendations.
        """
        results = await qdrant_store.retrieve("interview_sessions", [session_id])
        if not results:
            return {"error": "Session not found"}

        session = dict(results[0].get("payload", {}))
        evaluations = session.get("evaluations", [])
        scores = [e.get("score", 0) for e in evaluations]
        technical_scores = [e.get("technical_score", 0) for e in evaluations]
        communication_scores = [e.get("communication_score", 0) for e in evaluations]
        problem_solving_scores = [e.get("problem_solving_score", 0) for e in evaluations]

        def avg(vals):
            return round(sum(vals) / len(vals), 1) if vals else 0.0

        report = {
            "session_id": session_id,
            "student_id": session.get("student_id", ""),
            "interviewee_name": interviewee_name,
            "target_role": session.get("target_role", ""),
            "experience_level": session.get("experience_level", ""),
            "total_questions": len(evaluations),
            "overall_score": avg(scores),
            "dimension_scores": {
                "technical": avg(technical_scores),
                "communication": avg(communication_scores),
                "problem_solving": avg(problem_solving_scores),
            },
            "strengths": await self._aggregate_feedback(evaluations, "strengths"),
            "improvements": await self._aggregate_feedback(evaluations, "improvements"),
            "hiring_recommendation": await self._generate_hiring_recommendation(
                avg(scores), len(evaluations), evaluations,
            ),
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }

        session["status"] = "completed"
        session["report"] = report
        session["completed_at"] = report["completed_at"]

        # Generate and store embedding for the session
        if qdrant_store.is_available and embedding_service.is_available:
            session_text = self._session_to_text(session)
            embedding = await embedding_service.embed_passage(session_text)
            if embedding:
                dim = len(embedding)
                await qdrant_store.upsert("interview_sessions", session_id, embedding, session)
            else:
                await qdrant_store.set_payload("interview_sessions", session_id, session)
        elif qdrant_store.is_available:
            await qdrant_store.set_payload("interview_sessions", session_id, session)

        metrics.increment("interview.end_session")
        return report

    async def get_session_history(
        self,
        student_id: str,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Retrieve past interview sessions for a student."""
        results = await qdrant_store.scroll(
            "interview_sessions",
            filters={"student_id": student_id},
            limit=limit,
        )
        sessions = []
        for point in results.get("points", []):
            payload = point.get("payload", {})
            sessions.append({
                "session_id": point["id"],
                "target_role": payload.get("target_role", ""),
                "experience_level": payload.get("experience_level", ""),
                "status": payload.get("status", "unknown"),
                "questions_asked": len(payload.get("questions_asked", [])),
                "overall_score": payload.get("report", {}).get("overall_score"),
                "completed_at": payload.get("completed_at"),
            })

        sessions.sort(key=lambda s: s.get("completed_at") or "", reverse=True)
        return sessions

    async def generate_follow_up(
        self,
        session_id: str,
        weakness: str,
    ) -> Dict[str, Any]:
        """Generate a follow-up question targeting a specific weakness.

        Args:
            session_id: Interview session ID.
            weakness: The weakness to probe.

        Returns:
            Follow-up question dict.
        """
        results = await qdrant_store.retrieve("interview_sessions", [session_id])
        if not results:
            return {"error": "Session not found"}

        session = results[0].get("payload", {})
        previous_questions = session.get("questions_asked", [])

        result = await llm_router.complete_with_prompt(
            task=TaskType.INTERVIEW,
            prompt_name="interview_question",
            target_role=session.get("target_role", ""),
            experience_level=session.get("experience_level", "mid"),
            strong_areas="",
            areas_to_assess=weakness,
            previous_questions=", ".join(previous_questions),
        )

        result["is_follow_up"] = True
        result["target_weakness"] = weakness
        return result

    async def _aggregate_feedback(
        self,
        evaluations: List[Dict[str, Any]],
        key: str,
        max_items: int = 5,
    ) -> List[str]:
        """Aggregate strengths or improvements across evaluations."""
        items = []
        seen: set = set()
        for ev in evaluations:
            for item in ev.get(key, []):
                normalized = item.lower().strip()
                if normalized not in seen and len(items) < max_items:
                    seen.add(normalized)
                    items.append(item)
        return items

    async def _generate_hiring_recommendation(
        self,
        overall_score: float,
        total_questions: int,
        evaluations: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Generate a hiring recommendation based on aggregate scores."""
        if total_questions < 2:
            return {
                "decision": "insufficient_data",
                "confidence": 0.0,
                "rationale": "Need at least 2 questions for a meaningful recommendation.",
            }

        if overall_score >= 85:
            decision = "strong_hire"
            confidence = min(0.9, 0.5 + total_questions * 0.05)
        elif overall_score >= 70:
            decision = "hire"
            confidence = min(0.7, 0.4 + total_questions * 0.04)
        elif overall_score >= 50:
            decision = "consider"
            confidence = min(0.5, 0.3 + total_questions * 0.03)
        else:
            decision = "no_hire"
            confidence = min(0.8, 0.5 + total_questions * 0.04)

        return {
            "decision": decision,
            "confidence": round(confidence, 2),
            "overall_score": overall_score,
            "questions_evaluated": total_questions,
        }

    def _session_to_text(self, session: Dict[str, Any]) -> str:
        """Convert session to text for embedding."""
        parts = [
            f"Role: {session.get('target_role', '')}",
            f"Level: {session.get('experience_level', '')}",
        ]
        for ev in session.get("evaluations", []):
            parts.append(f"Q: {ev.get('question', '')}")
            parts.append(f"A: {ev.get('response', '')[:200]}")
        return " ".join(parts)


# Singleton
interview_agent = InterviewAgent()

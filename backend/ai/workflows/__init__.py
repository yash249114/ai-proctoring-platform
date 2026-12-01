"""LangGraph workflows for AI pipelines.

Each workflow is a compiled StateGraph that can be invoked with an input dict.
Workflows are composable, testable, and use the shared prompt templates.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from ai.core.types import TaskType, WorkflowState
from ai.core.prompts import PromptLibrary
from ai.llm.router import llm_router
from ai.rag.pipeline import rag_pipeline
from ai.observability.metrics import metrics
from ai.observability.tracing import tracing

logger = logging.getLogger(__name__)

try:
    from langgraph.graph import END, StateGraph
    LANGGRAPH_AVAILABLE = True
except ImportError:
    LANGGRAPH_AVAILABLE = False
    logger.warning("LangGraph not installed — workflows will use sequential fallback")


# ── Evaluation Workflow ─────────────────────────────────────────────

def build_evaluation_workflow():
    """Build the RAG-enhanced evaluation workflow.

    Graph:
        retrieve_context → analyze_code → grade_with_rubric → generate_feedback → END
    """
    if not LANGGRAPH_AVAILABLE:
        return None

    class EvalState(Dict):
        pass

    graph = StateGraph(dict)

    async def retrieve_context(state: Dict) -> Dict:
        question = state.get("question", {})
        answer = state.get("answer", "")
        student_id = state.get("student_id")

        rag_ctx = await rag_pipeline.retrieve_for_evaluation(
            question=question,
            student_answer=answer,
            student_id=student_id,
        )

        state["rag_context"] = rag_ctx.to_prompt_context()
        state["similar_questions"] = [
            {"id": r.id, "score": r.score, "payload": r.payload}
            for r in rag_ctx.similar_questions
        ]
        state["reference_solutions"] = [
            {"id": r.id, "score": r.score, "payload": r.payload}
            for r in rag_ctx.reference_solutions
        ]
        metrics.increment("workflow.evaluation.retrieve_context")
        return state

    async def analyze_code(state: Dict) -> Dict:
        question = state.get("question", {})
        code = state.get("answer", "")
        language = state.get("language", "python")
        rag_context = state.get("rag_context", "")

        rendered = PromptLibrary.render(
            "code_evaluation",
            title=question.get("title", ""),
            description=question.get("description", ""),
            constraints=question.get("constraints", "None"),
            sample_input=question.get("sample_input", "None"),
            sample_output=question.get("sample_output", "None"),
            language=language,
            code=code,
            rag_context=rag_context,
        )

        result = await llm_router.complete_json(
            task=TaskType.EVALUATION,
            messages=[{"role": "user", "content": rendered}],
            temperature=0.1,
            max_tokens=1500,
        )

        state["evaluation"] = result
        state["score"] = result.get("score", 0)
        state["verdict"] = result.get("verdict", "unknown")
        state["reasoning"] = result.get("reasoning", "")
        state["evidence"] = result.get("evidence", [])
        metrics.increment("workflow.evaluation.analyze_code")
        return state

    async def generate_feedback(state: Dict) -> Dict:
        question = state.get("question", {})
        code = state.get("answer", "")
        evaluation = state.get("evaluation", {})
        language = state.get("language", "python")

        student_history_ctx = ""
        student_id = state.get("student_id")
        if student_id:
            history = state.get("reference_solutions", [])
            if history:
                student_history_ctx = f"Previous attempts: {len(history)} similar problems reviewed."

        try:
            feedback = await llm_router.complete_with_prompt(
                task=TaskType.FEEDBACK,
                prompt_name="generate_feedback",
                question_title=question.get("title", ""),
                question_description=question.get("description", "")[:200],
                language=language,
                student_code=code[:500],
                time_complexity=evaluation.get("time_complexity", "N/A"),
                space_complexity=evaluation.get("space_complexity", "N/A"),
                code_quality=str(evaluation.get("rubric_scores", {}).get("code_quality", "N/A")),
                verdict=evaluation.get("verdict", "unknown"),
                student_history_context=student_history_ctx,
            )
            state["feedback"] = feedback
        except Exception as e:
            logger.error("Feedback generation failed: %s", e)
            state["feedback"] = {"error": str(e)}

        metrics.increment("workflow.evaluation.generate_feedback")
        return state

    graph.add_node("retrieve_context", retrieve_context)
    graph.add_node("analyze_code", analyze_code)
    graph.add_node("generate_feedback", generate_feedback)

    graph.set_entry_point("retrieve_context")
    graph.add_edge("retrieve_context", "analyze_code")
    graph.add_edge("analyze_code", "generate_feedback")
    graph.add_edge("generate_feedback", END)

    return graph.compile()


# ── Proctoring Workflow ─────────────────────────────────────────────

def build_proctoring_workflow():
    """Build the proctoring analysis workflow.

    Graph:
        analyze_signals → assess_risk → decide_action → END
    """
    if not LANGGRAPH_AVAILABLE:
        return None

    graph = StateGraph(dict)

    async def analyze_signals(state: Dict) -> Dict:
        """Collect and normalize proctoring signals."""
        events = state.get("events", [])
        session_id = state.get("session_id", "")

        tab_switches = sum(1 for e in events if e.get("event") == "tab_switch")
        phone_detections = sum(1 for e in events if e.get("event") == "phone_detected")
        face_away_events = [e for e in events if e.get("event") == "face_away"]
        multiple_faces = sum(1 for e in events if e.get("event") == "multiple_faces")
        audio_anomalies = sum(1 for e in events if e.get("event") == "audio_anomaly")

        face_away_count = len(face_away_events)
        face_away_total_sec = sum(e.get("duration_seconds", 0) for e in face_away_events)

        state["tab_switches"] = tab_switches
        state["phone_detections"] = phone_detections
        state["face_away_events"] = face_away_count
        state["face_away_total_sec"] = face_away_total_sec
        state["multiple_faces"] = multiple_faces
        state["audio_anomalies"] = audio_anomalies
        state["total_events"] = len(events)

        metrics.increment("workflow.proctoring.analyze_signals")
        return state

    async def assess_risk(state: Dict) -> Dict:
        """Use LLM to assess overall risk."""
        from ai.core.config import ai_config

        rendered = PromptLibrary.render(
            "proctoring_risk_analysis",
            tab_switches=str(state.get("tab_switches", 0)),
            phone_detections=str(state.get("phone_detections", 0)),
            face_away_events=str(state.get("face_away_events", 0)),
            multiple_faces=str(state.get("multiple_faces", 0)),
            audio_anomalies=str(state.get("audio_anomalies", 0)),
            session_duration_min=str(state.get("session_duration_min", 0)),
            answer_pattern=state.get("answer_pattern", "normal"),
            max_tab_switches=str(ai_config.max_tab_switches),
            max_phone_detections=str(ai_config.max_phone_detections),
            max_face_away_seconds=str(ai_config.max_face_away_seconds),
        )

        result = await llm_router.complete_json(
            task=TaskType.PROCTORING,
            messages=[{"role": "user", "content": rendered}],
            temperature=0.0,
            max_tokens=500,
        )

        state["risk_assessment"] = result
        state["risk_score"] = result.get("risk_score", 0.0)
        state["recommended_action"] = result.get("recommended_action", "continue")

        metrics.increment("workflow.proctoring.assess_risk")
        return state

    async def decide_action(state: Dict) -> Dict:
        """Final action decision based on risk assessment."""
        risk_score = state.get("risk_score", 0.0)
        from ai.core.config import ai_config

        if risk_score >= ai_config.risk_score_disqualify:
            state["action"] = "disqualify"
            state["action_reason"] = state.get("risk_assessment", {}).get("reasoning", "High risk score")
        elif risk_score >= ai_config.risk_score_warning:
            state["action"] = "warning"
            state["action_reason"] = state.get("risk_assessment", {}).get("reasoning", "Moderate risk")
        else:
            state["action"] = "continue"
            state["action_reason"] = "Risk within acceptable limits"

        metrics.increment("workflow.proctoring.decide_action")
        return state

    graph.add_node("analyze_signals", analyze_signals)
    graph.add_node("assess_risk", assess_risk)
    graph.add_node("decide_action", decide_action)

    graph.set_entry_point("analyze_signals")
    graph.add_edge("analyze_signals", "assess_risk")
    graph.add_edge("assess_risk", "decide_action")
    graph.add_edge("decide_action", END)

    return graph.compile()


# ── Tutoring Workflow ───────────────────────────────────────────────

def build_tutoring_workflow():
    """Build the AI tutor workflow.

    Graph:
        retrieve_knowledge → generate_explanation → suggest_practice → END
    """
    if not LANGGRAPH_AVAILABLE:
        return None

    graph = StateGraph(dict)

    async def retrieve_knowledge(state: Dict) -> Dict:
        topic = state.get("topic", "")
        question = state.get("question", "")
        student_id = state.get("student_id")
        skill_level = state.get("skill_level", "intermediate")

        rag_ctx = await rag_pipeline.retrieve_for_tutoring(
            topic=topic or question,
            student_id=student_id,
            skill_level=skill_level,
        )

        state["knowledge_context"] = rag_ctx.to_prompt_context()
        state["relevant_articles"] = [
            {"id": r.id, "title": r.payload.get("title", ""), "score": r.score}
            for r in rag_ctx.knowledge_articles
        ]
        state["practice_questions"] = [
            {"id": r.id, "title": r.payload.get("title", ""), "difficulty": r.payload.get("difficulty", "")}
            for r in rag_ctx.similar_questions
        ]

        metrics.increment("workflow.tutoring.retrieve_knowledge")
        return state

    async def generate_explanation(state: Dict) -> Dict:
        topic = state.get("topic", "")
        question = state.get("question", "")
        skill_level = state.get("skill_level", "intermediate")
        weak_areas = state.get("weak_areas", [])
        recent_performance = state.get("recent_performance", "N/A")
        knowledge_context = state.get("knowledge_context", "")

        result = await llm_router.complete_with_prompt(
            task=TaskType.TUTORING,
            prompt_name="tutor_explanation",
            topic=topic,
            question=question,
            skill_level=skill_level,
            weak_areas=", ".join(weak_areas) if weak_areas else "none identified",
            recent_performance=recent_performance,
            knowledge_context=knowledge_context,
        )

        state["explanation_result"] = result
        state["explanation"] = result.get("explanation", "")
        state["examples"] = result.get("examples", [])
        state["practice_suggestions"] = result.get("practice_suggestions", [])

        metrics.increment("workflow.tutoring.generate_explanation")
        return state

    graph.add_node("retrieve_knowledge", retrieve_knowledge)
    graph.add_node("generate_explanation", generate_explanation)

    graph.set_entry_point("retrieve_knowledge")
    graph.add_edge("retrieve_knowledge", "generate_explanation")
    graph.add_edge("generate_explanation", END)

    return graph.compile()


# ── Interview Workflow ──────────────────────────────────────────────

def build_interview_workflow():
    """Build the interview coach workflow.

    Graph:
        retrieve_context → generate_question → END
    """
    if not LANGGRAPH_AVAILABLE:
        return None

    graph = StateGraph(dict)

    async def retrieve_context(state: Dict) -> Dict:
        target_role = state.get("target_role", "")
        experience_level = state.get("experience_level", "mid")
        previous_questions = state.get("previous_questions", [])

        rag_ctx = await rag_pipeline.retrieve_for_interview(
            target_role=target_role,
            experience_level=experience_level,
            previous_questions=previous_questions,
        )

        state["rag_context"] = rag_ctx.to_prompt_context()
        state["available_questions"] = [
            {"id": r.id, "title": r.payload.get("title", ""), "difficulty": r.payload.get("difficulty", "")}
            for r in rag_ctx.similar_questions
        ]

        metrics.increment("workflow.interview.retrieve_context")
        return state

    async def generate_question(state: Dict) -> Dict:
        target_role = state.get("target_role", "")
        experience_level = state.get("experience_level", "mid")
        strong_areas = state.get("strong_areas", [])
        areas_to_assess = state.get("areas_to_assess", [])
        previous_questions = state.get("previous_questions", [])

        result = await llm_router.complete_with_prompt(
            task=TaskType.INTERVIEW,
            prompt_name="interview_question",
            target_role=target_role,
            experience_level=experience_level,
            strong_areas=", ".join(strong_areas) if strong_areas else "general",
            areas_to_assess=", ".join(areas_to_assess) if areas_to_assess else "general technical",
            previous_questions=", ".join(previous_questions[-5:]) if previous_questions else "none",
        )

        state["interview_question"] = result
        state["question"] = result.get("question", "")
        state["question_category"] = result.get("category", "")
        state["question_difficulty"] = result.get("difficulty", "medium")

        metrics.increment("workflow.interview.generate_question")
        return state

    graph.add_node("retrieve_context", retrieve_context)
    graph.add_node("generate_question", generate_question)

    graph.set_entry_point("retrieve_context")
    graph.add_edge("retrieve_context", "generate_question")
    graph.add_edge("generate_question", END)

    return graph.compile()


# ── Compiled Workflows (singletons) ────────────────────────────────

evaluation_workflow = build_evaluation_workflow()
proctoring_workflow = build_proctoring_workflow()
tutoring_workflow = build_tutoring_workflow()
interview_workflow = build_interview_workflow()


# ── Sequential fallback runner ──────────────────────────────────────

async def run_sequential_workflow(
    workflow_type: str,
    initial_state: Dict[str, Any],
) -> Dict[str, Any]:
    """Run a workflow sequentially when LangGraph is unavailable.

    This mirrors the graph's node execution order for each workflow type.
    """
    state = dict(initial_state)

    if workflow_type == "evaluation":
        from ai.rag.pipeline import rag_pipeline as rp
        from ai.core.prompts import PromptLibrary as PL
        from ai.core.types import TaskType as TT
        from ai.llm.router import llm_router as lr

        question = state.get("question", {})
        answer = state.get("answer", "")
        student_id = state.get("student_id")

        # retrieve_context
        rag_ctx = await rp.retrieve_for_evaluation(question, answer, student_id)
        state["rag_context"] = rag_ctx.to_prompt_context()

        # analyze_code
        rendered = PL.render(
            "code_evaluation",
            title=question.get("title", ""),
            description=question.get("description", ""),
            constraints=question.get("constraints", "None"),
            sample_input=question.get("sample_input", "None"),
            sample_output=question.get("sample_output", "None"),
            language=state.get("language", "python"),
            code=answer,
            rag_context=state["rag_context"],
        )
        result = await lr.complete_json(
            task=TT.EVALUATION,
            messages=[{"role": "user", "content": rendered}],
            temperature=0.1,
            max_tokens=1500,
        )
        state["evaluation"] = result
        state["score"] = result.get("score", 0)

        # generate_feedback
        try:
            feedback = await lr.complete_with_prompt(
                task=TT.FEEDBACK,
                prompt_name="generate_feedback",
                question_title=question.get("title", ""),
                question_description=question.get("description", "")[:200],
                language=state.get("language", "python"),
                student_code=answer[:500],
                time_complexity=result.get("time_complexity", "N/A"),
                space_complexity=result.get("space_complexity", "N/A"),
                code_quality=str(result.get("rubric_scores", {}).get("code_quality", "N/A")),
                verdict=result.get("verdict", "unknown"),
                student_history_context="",
            )
            state["feedback"] = feedback
        except Exception as e:
            state["feedback"] = {"error": str(e)}

    elif workflow_type == "proctoring":
        events = state.get("events", [])
        state["tab_switches"] = sum(1 for e in events if e.get("event") == "tab_switch")
        state["phone_detections"] = sum(1 for e in events if e.get("event") == "phone_detected")
        face_away = [e for e in events if e.get("event") == "face_away"]
        state["face_away_events"] = len(face_away)
        state["multiple_faces"] = sum(1 for e in events if e.get("event") == "multiple_faces")
        state["audio_anomalies"] = sum(1 for e in events if e.get("event") == "audio_anomaly")
        state["action"] = "continue"
        state["risk_score"] = 0.0

    elif workflow_type == "tutoring":
        from ai.rag.pipeline import rag_pipeline as rp
        from ai.llm.router import llm_router as lr
        from ai.core.types import TaskType as TT

        topic = state.get("topic", "")
        rag_ctx = await rp.retrieve_for_tutoring(topic, state.get("student_id"))
        state["knowledge_context"] = rag_ctx.to_prompt_context()

        result = await lr.complete_with_prompt(
            task=TT.TUTORING,
            prompt_name="tutor_explanation",
            topic=topic,
            question=state.get("question", ""),
            skill_level=state.get("skill_level", "intermediate"),
            weak_areas=", ".join(state.get("weak_areas", [])),
            recent_performance=state.get("recent_performance", "N/A"),
            knowledge_context=state["knowledge_context"],
        )
        state["explanation"] = result.get("explanation", "")

    elif workflow_type == "interview":
        from ai.rag.pipeline import rag_pipeline as rp
        from ai.llm.router import llm_router as lr
        from ai.core.types import TaskType as TT

        rag_ctx = await rp.retrieve_for_interview(
            state.get("target_role", ""),
            state.get("experience_level", "mid"),
            state.get("previous_questions", []),
        )

        result = await lr.complete_with_prompt(
            task=TT.INTERVIEW,
            prompt_name="interview_question",
            target_role=state.get("target_role", ""),
            experience_level=state.get("experience_level", "mid"),
            strong_areas=", ".join(state.get("strong_areas", [])),
            areas_to_assess=", ".join(state.get("areas_to_assess", [])),
            previous_questions=", ".join(state.get("previous_questions", [])[-5:]),
        )
        state["interview_question"] = result
        state["question"] = result.get("question", "")

    return state

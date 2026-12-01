"""LangGraph Evaluation Agent for RAG-enhanced grading."""

import json
import logging
from typing import TypedDict, Dict, List, Any, Optional, TYPE_CHECKING
from datetime import datetime, timezone

if TYPE_CHECKING:
    from langgraph.graph import StateGraph

try:
    from langgraph.graph import StateGraph, END
    LANGGRAPH_AVAILABLE = True
except ImportError:
    LANGGRAPH_AVAILABLE = False

try:
    from ai.rag.qdrant_store import qdrant_store
    from ai.rag.pipeline import rag_pipeline
    from ai.rag.search import semantic_search
    from ai.llm.router import llm_router
    from ai.core.types import TaskType, RAGContext
    from ai.core.prompts import PromptLibrary
    RAG_AVAILABLE = True
except ImportError:
    RAG_AVAILABLE = False

logger = logging.getLogger(__name__)


class EvaluationState(TypedDict):
    """State for the evaluation agent."""
    question: Dict
    answer: str
    student_id: Optional[str]
    similar_questions: List[Dict]
    reference_solutions: List[Dict]
    student_history: List[Dict]
    code_analysis: Dict
    test_results: Dict
    comparison: Dict
    feedback: str
    evaluation: Dict
    score: float
    confidence: float
    rag_context: str


class EvaluationAgent:
    """LangGraph-based evaluation agent with RAG."""
    
    def __init__(self):
        if RAG_AVAILABLE:
            self.qdrant_store = qdrant_store
            self.rag_pipeline = rag_pipeline
            self.semantic_search = semantic_search
            self.llm_router = llm_router
        else:
            logger.warning("RAG modules not available")
            self.qdrant_store = None
            self.rag_pipeline = None
            self.semantic_search = None
            self.llm_router = None
        
        # Build the graph
        if LANGGRAPH_AVAILABLE:
            self.graph = self._build_graph()
        else:
            self.graph = None
            logger.warning("LangGraph not available, using fallback evaluation")
    
    def _build_graph(self):
        """Build the evaluation state machine."""
        graph = StateGraph(EvaluationState)
        
        # Add nodes
        graph.add_node("retrieve_context", self.retrieve_context)
        graph.add_node("analyze_code", self.analyze_code)
        graph.add_node("execute_tests", self.execute_tests)
        graph.add_node("compare_solutions", self.compare_solutions)
        graph.add_node("generate_feedback", self.generate_feedback)
        graph.add_node("calculate_score", self.calculate_score)
        
        # Define edges
        graph.set_entry_point("retrieve_context")
        graph.add_edge("retrieve_context", "analyze_code")
        graph.add_edge("analyze_code", "execute_tests")
        graph.add_edge("execute_tests", "compare_solutions")
        graph.add_edge("compare_solutions", "generate_feedback")
        graph.add_edge("generate_feedback", "calculate_score")
        graph.add_edge("calculate_score", END)
        
        return graph.compile()
    
    async def retrieve_context(self, state: EvaluationState) -> Dict:
        """Retrieve similar questions and solutions via RAG."""
        question = state["question"]
        student_id = state.get("student_id")
        
        # Get comprehensive context via RAG pipeline
        context = await self.rag_pipeline.retrieve_for_evaluation(
            question=question,
            student_answer=state["answer"],
            student_id=student_id
        )
        
        # Build RAG context string
        rag_context = self._build_rag_context(context)
        
        return {
            "similar_questions": [
                {"id": r.id, "score": r.score, "payload": r.payload}
                for r in context.similar_questions
            ],
            "reference_solutions": [
                {"id": r.id, "score": r.score, "payload": r.payload}
                for r in context.reference_solutions
            ],
            "student_history": [
                {"id": r.id, "score": r.score, "payload": r.payload}
                for r in context.student_history
            ],
            "rag_context": rag_context
        }
    
    async def analyze_code(self, state: EvaluationState) -> Dict:
        """Analyze code structure and patterns using PromptLibrary."""
        code = state["answer"]
        question = state["question"]
        rag_context = state.get("rag_context", "")
        
        result = await self.llm_router.complete_with_prompt(
            task=TaskType.CODE_ANALYSIS,
            prompt_name="code_analysis",
            title=question.get('title', 'N/A'),
            description=question.get('description', 'N/A'),
            constraints=question.get('constraints', 'None'),
            code=code,
            rag_context=rag_context,
        )
        
        if "error" in result:
            return {
                "code_analysis": {
                    "time_complexity": "unknown",
                    "space_complexity": "unknown",
                    "code_quality_score": 50,
                    "potential_bugs": [],
                    "edge_cases_handled": False,
                    "algorithm_approach": "unknown"
                }
            }
        return {"code_analysis": result}
    
    async def execute_tests(self, state: EvaluationState) -> Dict:
        """Execute test cases (sandboxed)."""
        # Placeholder for sandboxed execution
        # In production, use Docker containers or similar
        
        question = state["question"]
        code = state["answer"]
        
        # Simulate test execution
        test_results = {
            "passed": 0,
            "failed": 0,
            "total": 0,
            "output": "Test execution not implemented",
            "execution_time": 0,
            "memory_usage": 0
        }
        
        # Check if sample input/output matches
        sample_input = question.get("sample_input")
        sample_output = question.get("sample_output")
        
        if sample_input and sample_output:
            test_results["total"] = 1
            # In production, actually execute code
            # For now, mark as not tested
            test_results["output"] = "Sample test case available"
        
        return {"test_results": test_results}
    
    async def compare_solutions(self, state: EvaluationState) -> Dict:
        """Compare with reference solutions using PromptLibrary."""
        code = state["answer"]
        reference_solutions = state.get("reference_solutions", [])
        rag_context = state.get("rag_context", "")
        
        if not reference_solutions:
            return {
                "comparison": {
                    "approach_match": "unknown",
                    "optimality": "unknown",
                    "differences": [],
                    "improvements_possible": []
                }
            }
        
        ref_text = "\n\n".join([
            f"Reference {i+1}:\nApproach: {sol.get('payload', {}).get('approach', 'N/A')}\n"
            f"Complexity: {sol.get('payload', {}).get('time_complexity', 'N/A')}"
            for i, sol in enumerate(reference_solutions[:3])
        ])
        
        result = await self.llm_router.complete_with_prompt(
            task=TaskType.EVALUATION,
            prompt_name="solution_comparison",
            code=code,
            reference_solutions=ref_text,
            rag_context=rag_context,
        )
        
        if "error" in result:
            return {
                "comparison": {
                    "approach_match": "unknown",
                    "optimality_score": 50,
                    "key_differences": [],
                    "improvements_possible": []
                }
            }
        return {"comparison": result}
    
    async def generate_feedback(self, state: EvaluationState) -> Dict:
        """Generate personalized feedback using PromptLibrary."""
        question = state["question"]
        code = state["answer"]
        code_analysis = state.get("code_analysis", {})
        comparison = state.get("comparison", {})
        student_history = state.get("student_history", [])
        
        history_context = ""
        if student_history:
            history_context = "STUDENT HISTORY:\n"
            for h in student_history[:3]:
                payload = h.get("payload", {})
                history_context += f"- Previous performance: {payload.get('performance', {}).get('score', 'N/A')}\n"
        
        result = await self.llm_router.complete_with_prompt(
            task=TaskType.FEEDBACK,
            prompt_name="student_feedback",
            question_title=question.get('title', 'N/A'),
            question_description=question.get('description', 'N/A')[:200],
            student_code=code[:500],
            time_complexity=code_analysis.get('time_complexity', 'N/A'),
            space_complexity=code_analysis.get('space_complexity', 'N/A'),
            code_quality=str(code_analysis.get('code_quality_score', 'N/A')),
            verdict=comparison.get('approach_match', 'N/A'),
            student_history_context=history_context,
        )
        
        if "error" in result:
            return {
                "feedback": json.dumps({
                    "strengths": [],
                    "improvements": [],
                    "suggestions": [],
                    "resources": [],
                    "overall_message": "Thank you for your submission."
                })
            }
        return {"feedback": json.dumps(result)}
    
    async def calculate_score(self, state: EvaluationState) -> Dict:
        """Calculate final score with confidence."""
        code_analysis = state.get("code_analysis", {})
        test_results = state.get("test_results", {})
        comparison = state.get("comparison", {})
        
        # Calculate score based on multiple factors
        factors = {
            "code_quality": code_analysis.get("code_quality_score", 50),
            "test_pass_rate": (test_results.get("passed", 0) / max(test_results.get("total", 1), 1)) * 100,
            "optimality": comparison.get("optimality_score", 50),
            "edge_cases": 100 if code_analysis.get("edge_cases_handled", False) else 0
        }
        
        # Weighted average
        weights = {
            "code_quality": 0.3,
            "test_pass_rate": 0.4,
            "optimality": 0.2,
            "edge_cases": 0.1
        }
        
        score = sum(factors[k] * weights[k] for k in factors)
        
        # Calculate confidence based on available data
        confidence_factors = []
        if code_analysis.get("time_complexity") != "unknown":
            confidence_factors.append(0.25)
        if test_results.get("total", 0) > 0:
            confidence_factors.append(0.25)
        if comparison.get("approach_match") != "unknown":
            confidence_factors.append(0.25)
        if state.get("rag_context"):
            confidence_factors.append(0.25)
        
        confidence = sum(confidence_factors) if confidence_factors else 0.5
        
        return {
            "score": round(score, 2),
            "confidence": round(confidence, 2),
            "evaluation": {
                "factors": factors,
                "weights": weights,
                "final_score": round(score, 2),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        }
    
    def _build_rag_context(self, context: "RAGContext") -> str:
        """Build RAG context string from RAGContext object."""
        parts = []
        
        if context.similar_questions:
            parts.append("SIMILAR PROBLEMS:")
            for i, sq in enumerate(context.similar_questions[:3], 1):
                parts.append(f"{i}. {sq.payload.get('title', 'N/A')}")
        
        if context.reference_solutions:
            parts.append("\nREFERENCE SOLUTIONS:")
            for i, rs in enumerate(context.reference_solutions[:3], 1):
                parts.append(f"{i}. Approach: {rs.payload.get('approach', 'N/A')}")
        
        return "\n".join(parts)
    
    async def evaluate(self, question: Dict, answer: str, student_id: Optional[str] = None) -> Dict:
        """Run full evaluation pipeline.
        
        Args:
            question: Question dictionary
            answer: Student's answer
            student_id: Optional student ID for history
            
        Returns:
            Complete evaluation results
        """
        initial_state = EvaluationState(
            question=question,
            answer=answer,
            student_id=student_id,
            similar_questions=[],
            reference_solutions=[],
            student_history=[],
            code_analysis={},
            test_results={},
            comparison={},
            feedback="",
            evaluation={},
            score=0.0,
            confidence=0.0,
            rag_context=""
        )
        
        if self.graph is not None:
            # Use LangGraph
            result = await self.graph.ainvoke(initial_state)
        else:
            # Fallback: run steps sequentially
            result = await self._fallback_evaluate(initial_state)
        
        return result
    
    async def _fallback_evaluate(self, state: EvaluationState) -> Dict:
        """Fallback evaluation when LangGraph is not available."""
        # Run steps sequentially
        context_result = await self.retrieve_context(state)
        state.update(context_result)
        
        analysis_result = await self.analyze_code(state)
        state.update(analysis_result)
        
        test_result = await self.execute_tests(state)
        state.update(test_result)
        
        comparison_result = await self.compare_solutions(state)
        state.update(comparison_result)
        
        feedback_result = await self.generate_feedback(state)
        state.update(feedback_result)
        
        score_result = await self.calculate_score(state)
        state.update(score_result)
        
        return state


# Singleton instance
evaluation_agent = EvaluationAgent()

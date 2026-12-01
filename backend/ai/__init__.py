"""AI Module — core AI components for the Albus platform.

Modules:
    core: Types, config, prompt templates, utilities
    llm: LiteLLM model gateway
    rag: Embeddings, Qdrant store, RAG pipeline, semantic search
    evaluation: Explainable grading with rubrics
    agents: LangGraph agents (proctoring, evaluation, tutor, interview, generator)
    workflows: Composable LangGraph pipelines
    vision: Computer vision (face, gaze, phone, audio)
    knowledge: Knowledge base and student profiles
    services: Ingestion and recommendation pipelines
    observability: OpenTelemetry + Langfuse tracing
"""

from ai.core.types import (
    TaskType,
    ModelTier,
    EvaluationResult,
    GradingRubric,
    StudentProfile,
    SearchResult,
    RAGContext,
    PromptTemplate,
    WorkflowState,
)
from ai.core.config import ai_config, AIConfig
from ai.core.prompts import PromptLibrary
from ai.core.utils import parse_json_response, chunk_text
from ai.llm.router import llm_router, LLMRouter
from ai.rag.embeddings import embedding_service, EmbeddingService
from ai.rag.qdrant_store import qdrant_store, QdrantStore
from ai.rag.pipeline import rag_pipeline, RAGPipeline
from ai.rag.search import semantic_search, SemanticSearch
from ai.rag.keyword_index import keyword_index_manager, KeywordIndexManager, BM25Index
from ai.rag.hybrid_search import hybrid_search, HybridSearch
from ai.evaluation.grading import explainable_grader, ExplainableGrader
from ai.knowledge.knowledge_graph import knowledge_graph, KnowledgeGraph, GraphNode, GraphEdge
from ai.services.adaptive_learning import (
    knowledge_state, KnowledgeState,
    spaced_repetition, SpacedRepetitionScheduler,
    adaptive_planner, AdaptiveStudyPlanner,
    adaptive_tutor, AdaptiveTutor,
)
from ai.services.ingestion import ingestion_pipeline, IngestionPipeline
from ai.services.analytics import analytics, AnalyticsService
from ai.services.recommendations import recommendation_engine, RecommendationEngine
from ai.observability.tracing import tracing, TracingService
from ai.observability.metrics import metrics, MetricsService

__all__ = [
    # Core
    "TaskType", "ModelTier", "EvaluationResult", "GradingRubric",
    "StudentProfile", "SearchResult", "RAGContext", "PromptTemplate",
    "WorkflowState", "AIConfig", "ai_config", "PromptLibrary",
    "parse_json_response", "chunk_text",
    # LLM
    "llm_router", "LLMRouter",
    # RAG
    "embedding_service", "EmbeddingService",
    "qdrant_store", "QdrantStore",
    "rag_pipeline", "RAGPipeline",
    "semantic_search", "SemanticSearch",
    "keyword_index_manager", "KeywordIndexManager", "BM25Index",
    "hybrid_search", "HybridSearch",
    # Evaluation
    "explainable_grader", "ExplainableGrader",
    # Knowledge
    "knowledge_graph", "KnowledgeGraph", "GraphNode", "GraphEdge",
    # Services
    "ingestion_pipeline", "IngestionPipeline",
    "recommendation_engine", "RecommendationEngine",
    "analytics", "AnalyticsService",
    "knowledge_state", "KnowledgeState",
    "spaced_repetition", "SpacedRepetitionScheduler",
    "adaptive_planner", "AdaptiveStudyPlanner",
    "adaptive_tutor", "AdaptiveTutor",
    # Observability
    "tracing", "TracingService",
    "metrics", "MetricsService",
]

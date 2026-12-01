"""Knowledge module — knowledge base, student profiles, knowledge graph."""

from ai.knowledge.knowledge_base import knowledge_base, KnowledgeBase
from ai.knowledge.student_profiles import student_profile_manager, StudentProfileManager
from ai.knowledge.knowledge_graph import knowledge_graph, KnowledgeGraph, GraphNode, GraphEdge

__all__ = [
    "knowledge_base", "KnowledgeBase",
    "student_profile_manager", "StudentProfileManager",
    "knowledge_graph", "KnowledgeGraph", "GraphNode", "GraphEdge",
]

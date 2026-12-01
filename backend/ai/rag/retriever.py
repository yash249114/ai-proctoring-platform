"""Document retriever for RAG operations."""

from typing import Dict, List, Optional
import logging

from ai.rag.rag_engine import rag_engine
from ai.rag.embeddings import embedding_service

logger = logging.getLogger(__name__)


class DocumentRetriever:
    """Specialized retriever for different document types."""
    
    def __init__(self):
        self.rag_engine = rag_engine
    
    async def retrieve_questions(
        self,
        query: str,
        difficulty: Optional[str] = None,
        question_type: Optional[str] = None,
        tags: Optional[List[str]] = None,
        k: int = 5
    ) -> List[Dict]:
        """Retrieve questions with optional filters.
        
        Args:
            query: Search query
            difficulty: Filter by difficulty
            question_type: Filter by question type
            tags: Filter by tags
            k: Number of results
            
        Returns:
            List of matching questions
        """
        filters = {}
        
        if difficulty:
            filters["difficulty"] = difficulty
        if question_type:
            filters["type"] = question_type
        
        if filters:
            return await self.rag_engine.retrieve_by_filter(
                query=query,
                filters=filters,
                k=k,
                collection="questions"
            )
        else:
            return await self.rag_engine.retrieve_similar(
                query=query,
                k=k,
                collection="questions"
            )
    
    async def retrieve_solutions(
        self,
        query: str,
        question_id: Optional[str] = None,
        k: int = 3
    ) -> List[Dict]:
        """Retrieve solution patterns.
        
        Args:
            query: Search query
            question_id: Filter by question ID
            k: Number of results
            
        Returns:
            List of matching solutions
        """
        if question_id:
            # Search for solutions to specific question
            results = await self.rag_engine.retrieve_similar(
                query=query,
                k=k,
                collection="solutions"
            )
            # Filter by question_id
            return [r for r in results if r.get("payload", {}).get("question_id") == question_id]
        
        return await self.rag_engine.retrieve_similar(
            query=query,
            k=k,
            collection="solutions"
        )
    
    async def retrieve_knowledge(
        self,
        query: str,
        topic: Optional[str] = None,
        k: int = 5
    ) -> List[Dict]:
        """Retrieve knowledge base articles.
        
        Args:
            query: Search query
            topic: Filter by topic
            k: Number of results
            
        Returns:
            List of matching articles
        """
        filters = {}
        if topic:
            filters["topic"] = topic
        
        if filters:
            return await self.rag_engine.retrieve_by_filter(
                query=query,
                filters=filters,
                k=k,
                collection="knowledge_base"
            )
        else:
            return await self.rag_engine.retrieve_similar(
                query=query,
                k=k,
                collection="knowledge_base"
            )
    
    async def retrieve_student_history(
        self,
        student_id: str,
        query: str,
        k: int = 5
    ) -> List[Dict]:
        """Retrieve student's past performance.
        
        Args:
            student_id: Student ID
            query: Search query
            k: Number of results
            
        Returns:
            List of historical records
        """
        filters = {"student_id": student_id}
        
        return await self.rag_engine.retrieve_by_filter(
            query=query,
            filters=filters,
            k=k,
            collection="student_history"
        )
    
    async def get_context_for_evaluation(
        self,
        question: Dict,
        student_answer: str,
        student_id: Optional[str] = None
    ) -> Dict:
        """Get comprehensive context for evaluation.
        
        Args:
            question: Question dictionary
            student_answer: Student's answer
            student_id: Optional student ID for history
            
        Returns:
            Context dictionary with all relevant information
        """
        context = {
            "similar_questions": [],
            "reference_solutions": [],
            "student_history": [],
            "knowledge_articles": []
        }
        
        # Retrieve similar questions
        query = f"{question.get('title', '')} {question.get('description', '')}"
        context["similar_questions"] = await self.retrieve_questions(
            query=query,
            k=3
        )
        
        # Retrieve reference solutions
        context["reference_solutions"] = await self.retrieve_solutions(
            query=f"{question.get('title', '')} {student_answer[:200]}",
            question_id=question.get("id"),
            k=3
        )
        
        # Retrieve student history if available
        if student_id:
            context["student_history"] = await self.retrieve_student_history(
                student_id=student_id,
                query=query,
                k=5
            )
        
        # Retrieve relevant knowledge
        context["knowledge_articles"] = await self.retrieve_knowledge(
            query=query,
            k=3
        )
        
        return context


# Singleton instance
document_retriever = DocumentRetriever()

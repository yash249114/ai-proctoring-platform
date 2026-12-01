"""RAG (Retrieval-Augmented Generation) Engine for evaluation."""

import json
import logging
from typing import Dict, List, Optional
from datetime import datetime, timezone

try:
    from qdrant_client import QdrantClient
    from qdrant_client.models import VectorParams, Distance, PointStruct, Filter, FieldCondition, MatchValue
    QDRANT_AVAILABLE = True
except ImportError:
    QDRANT_AVAILABLE = False

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False

from config import QDRANT_URL, QDRANT_API_KEY, EMBEDDING_MODEL

logger = logging.getLogger(__name__)


class RAGEngine:
    """RAG-powered evaluation engine with semantic search."""
    
    def __init__(self):
        self.embedding_model_name = EMBEDDING_MODEL
        self.embedding_model = None
        self.qdrant_client = None
        self.collections_initialized = False
        
        self._initialize_embeddings()
        self._initialize_qdrant()
    
    def _initialize_embeddings(self):
        """Initialize embedding model."""
        if SENTENCE_TRANSFORMERS_AVAILABLE:
            try:
                self.embedding_model = SentenceTransformer(self.embedding_model_name)
                logger.info(f"Loaded embedding model: {self.embedding_model_name}")
            except Exception as e:
                logger.error(f"Failed to load embedding model: {e}")
        else:
            logger.warning("sentence-transformers not available")
    
    def _initialize_qdrant(self):
        """Initialize Qdrant client."""
        if QDRANT_AVAILABLE:
            try:
                self.qdrant_client = QdrantClient(
                    url=QDRANT_URL,
                    api_key=QDRANT_API_KEY if QDRANT_API_KEY else None
                )
                self._init_collections()
                logger.info("Connected to Qdrant")
            except Exception as e:
                logger.error(f"Failed to connect to Qdrant: {e}")
        else:
            logger.warning("qdrant-client not available")
    
    def _init_collections(self):
        """Initialize Qdrant collections."""
        collections = {
            "questions": VectorParams(size=1024, distance=Distance.COSINE),
            "solutions": VectorParams(size=1024, distance=Distance.COSINE),
            "knowledge_base": VectorParams(size=1024, distance=Distance.COSINE),
            "student_history": VectorParams(size=1024, distance=Distance.COSINE)
        }
        
        for name, config in collections.items():
            try:
                self.qdrant_client.get_collection(name)
            except:
                try:
                    self.qdrant_client.create_collection(
                        collection_name=name,
                        vectors_config=config
                    )
                    logger.info(f"Created collection: {name}")
                except Exception as e:
                    logger.error(f"Failed to create collection {name}: {e}")
        
        self.collections_initialized = True
    
    def _get_embedding(self, text: str) -> List[float]:
        """Get embedding for text."""
        if self.embedding_model is None:
            raise ValueError("Embedding model not available")
        
        embedding = self.embedding_model.encode(text, normalize_embeddings=True)
        return embedding.tolist()
    
    async def index_question(self, question: Dict) -> bool:
        """Index a question into the vector store.
        
        Args:
            question: Dictionary with question data
            
        Returns:
            True if successful, False otherwise
        """
        if self.qdrant_client is None or self.embedding_model is None:
            logger.warning("RAG not available for indexing")
            return False
        
        try:
            # Create text representation
            text = f"{question.get('title', '')}: {question.get('description', '')}"
            embedding = self._get_embedding(text)
            
            # Store in Qdrant
            self.qdrant_client.upsert(
                collection_name="questions",
                points=[PointStruct(
                    id=question["id"],
                    vector=embedding,
                    payload={
                        "title": question.get("title", ""),
                        "description": question.get("description", ""),
                        "type": question.get("type", ""),
                        "difficulty": question.get("difficulty", "medium"),
                        "tags": question.get("tags", []),
                        "constraints": question.get("constraints", ""),
                        "sample_input": question.get("sample_input", ""),
                        "sample_output": question.get("sample_output", ""),
                        "explanation": question.get("explanation", ""),
                        "created_at": datetime.now(timezone.utc).isoformat()
                    }
                )]
            )
            
            logger.info(f"Indexed question: {question.get('id')}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to index question: {e}")
            return False
    
    async def index_solution(self, question_id: str, solution: Dict) -> bool:
        """Index a solution pattern.
        
        Args:
            question_id: ID of the question
            solution: Dictionary with solution data
            
        Returns:
            True if successful, False otherwise
        """
        if self.qdrant_client is None or self.embedding_model is None:
            return False
        
        try:
            # Create text representation
            text = f"{solution.get('approach', '')}: {solution.get('code', '')}"
            embedding = self._get_embedding(text)
            
            # Store in Qdrant
            self.qdrant_client.upsert(
                collection_name="solutions",
                points=[PointStruct(
                    id=f"{question_id}_{solution.get('id', 'default')}",
                    vector=embedding,
                    payload={
                        "question_id": question_id,
                        "approach": solution.get("approach", ""),
                        "code": solution.get("code", ""),
                        "explanation": solution.get("explanation", ""),
                        "time_complexity": solution.get("time_complexity", ""),
                        "space_complexity": solution.get("space_complexity", ""),
                        "indexed_at": datetime.now(timezone.utc).isoformat()
                    }
                )]
            )
            
            return True
        
        except Exception as e:
            logger.error(f"Failed to index solution: {e}")
            return False
    
    async def retrieve_similar(self, query: str, k: int = 5, collection: str = "questions") -> List[Dict]:
        """Retrieve similar items using semantic search.
        
        Args:
            query: Search query
            k: Number of results to return
            collection: Collection to search
            
        Returns:
            List of similar items with scores
        """
        if self.qdrant_client is None or self.embedding_model is None:
            logger.warning("RAG not available for retrieval")
            return []
        
        try:
            query_embedding = self._get_embedding(query)
            
            results = self.qdrant_client.search(
                collection_name=collection,
                query_vector=query_embedding,
                limit=k
            )
            
            return [
                {
                    "id": r.id,
                    "score": r.score,
                    "payload": r.payload
                }
                for r in results
            ]
        
        except Exception as e:
            logger.error(f"Failed to retrieve similar items: {e}")
            return []
    
    async def retrieve_by_filter(
        self,
        query: str,
        filters: Dict,
        k: int = 5,
        collection: str = "questions"
    ) -> List[Dict]:
        """Retrieve with filters.
        
        Args:
            query: Search query
            filters: Filter conditions
            k: Number of results
            collection: Collection name
            
        Returns:
            Filtered results
        """
        if self.qdrant_client is None or self.embedding_model is None:
            return []
        
        try:
            query_embedding = self._get_embedding(query)
            
            # Build filter
            filter_conditions = []
            for key, value in filters.items():
                filter_conditions.append(
                    FieldCondition(
                        key=key,
                        match=MatchValue(value=value)
                    )
                )
            
            search_filter = Filter(must=filter_conditions) if filter_conditions else None
            
            results = self.qdrant_client.search(
                collection_name=collection,
                query_vector=query_embedding,
                query_filter=search_filter,
                limit=k
            )
            
            return [
                {
                    "id": r.id,
                    "score": r.score,
                    "payload": r.payload
                }
                for r in results
            ]
        
        except Exception as e:
            logger.error(f"Failed to retrieve with filter: {e}")
            return []
    
    async def evaluate_with_rag(self, question: Dict, answer: str) -> Dict:
        """Evaluate answer using RAG-enhanced prompting.
        
        Args:
            question: Question dictionary
            answer: Student's answer
            
        Returns:
            Evaluation results
        """
        # Retrieve similar questions and solutions
        similar_questions = await self.retrieve_similar(
            f"{question.get('title', '')} {question.get('description', '')}",
            k=3,
            collection="questions"
        )
        
        similar_solutions = await self.retrieve_similar(
            f"{question.get('title', '')} {answer[:200]}",
            k=3,
            collection="solutions"
        )
        
        # Build context for evaluation
        context = self._build_evaluation_context(
            question,
            similar_questions,
            similar_solutions
        )
        
        return {
            "context": context,
            "similar_questions": similar_questions,
            "similar_solutions": similar_solutions,
            "rag_enhanced": True
        }
    
    def _build_evaluation_context(
        self,
        question: Dict,
        similar_questions: List[Dict],
        similar_solutions: List[Dict]
    ) -> str:
        """Build context string for RAG-enhanced evaluation."""
        context_parts = []
        
        # Add similar questions
        if similar_questions:
            context_parts.append("SIMILAR PROBLEMS:")
            for i, sq in enumerate(similar_questions[:3], 1):
                payload = sq.get("payload", {})
                context_parts.append(
                    f"{i}. {payload.get('title', 'N/A')}\n"
                    f"   Difficulty: {payload.get('difficulty', 'N/A')}\n"
                    f"   Tags: {', '.join(payload.get('tags', []))}"
                )
        
        # Add similar solutions
        if similar_solutions:
            context_parts.append("\nREFERENCE SOLUTIONS:")
            for i, ss in enumerate(similar_solutions[:3], 1):
                payload = ss.get("payload", {})
                context_parts.append(
                    f"{i}. Approach: {payload.get('approach', 'N/A')}\n"
                    f"   Time: {payload.get('time_complexity', 'N/A')}\n"
                    f"   Space: {payload.get('space_complexity', 'N/A')}"
                )
        
        return "\n".join(context_parts)
    
    async def get_statistics(self) -> Dict:
        """Get statistics about the knowledge base."""
        stats = {
            "questions_indexed": 0,
            "solutions_indexed": 0,
            "collections": []
        }
        
        if self.qdrant_client is None:
            return stats
        
        try:
            for collection in ["questions", "solutions", "knowledge_base", "student_history"]:
                try:
                    info = self.qdrant_client.get_collection(collection)
                    stats[f"{collection}_indexed"] = info.points_count or 0
                    stats["collections"].append({
                        "name": collection,
                        "points": info.points_count or 0
                    })
                except:
                    pass
        except Exception as e:
            logger.error(f"Failed to get statistics: {e}")
        
        return stats


# Singleton instance
rag_engine = RAGEngine()

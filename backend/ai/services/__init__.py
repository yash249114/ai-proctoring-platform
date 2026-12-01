"""Services module — ingestion and recommendations."""

from ai.services.ingestion import ingestion_pipeline, IngestionPipeline
from ai.services.recommendations import recommendation_engine, RecommendationEngine

__all__ = [
    "ingestion_pipeline", "IngestionPipeline",
    "recommendation_engine", "RecommendationEngine",
]

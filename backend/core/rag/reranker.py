from typing import List, Dict, Any, Tuple
import numpy as np
import asyncio
import aiohttp
from sentence_transformers import CrossEncoder

from ...config import settings


class RerankerService:
    """Service for reranking retrieved assessments using cross-encoder."""
    
    def __init__(self):
        self.model = None
        self._load_model()
        
    def _load_model(self):
        """Load cross-encoder model for reranking."""
        try:
            # Using a lightweight but effective cross-encoder
            self.model = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')
            print("Loaded cross-encoder reranker model")
        except Exception as e:
            print(f"Error loading reranker model: {e}")
            self.model = None
            
    async def rerank(
        self,
        query: str,
        assessments: List[Dict[str, Any]],
        top_k: int = 10
    ) -> List[Tuple[Dict[str, Any], float]]:
        """Rerank assessments based on query relevance."""
        if not assessments or self.model is None:
            # Fallback to original order
            return [(a, 1.0 - i/len(assessments)) for i, a in enumerate(assessments)][:top_k]
            
        # Prepare pairs for cross-encoder
        pairs = []
        for assessment in assessments:
            context = f"{assessment.get('name', '')} | {assessment.get('description', '')} | {' '.join(assessment.get('skills', []))}"
            pairs.append([query, context[:512]])
            
        scores = self.model.predict(pairs)
        
        scored = list(zip(assessments, scores))
        scored.sort(key=lambda x: x[1], reverse=True)
        
        return scored[:top_k]


def get_reranker() -> RerankerService:
    _reranker = RerankerService()
    return _reranker
           
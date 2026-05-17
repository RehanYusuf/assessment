from typing import List, Union
import numpy as np
from sentence_transformers import SentenceTransformer
import asyncio
from functools import lru_cache

from ...config import settings


class EmbeddingService:
    """Service for generating embeddings using sentence-transformers."""
    
    def __init__(self):
        self.model = None
        self._load_model()
        
    def _load_model(self):
        """Load the sentence transformer model."""
        try:
            self.model = SentenceTransformer(settings.EMBEDDING_MODEL)
            self.model.eval()  # Set to evaluation mode
            print(f"Loaded embedding model: {settings.EMBEDDING_MODEL}")
        except Exception as e:
            print(f"Error loading embedding model: {e}")
            raise
    
    @lru_cache(maxsize=1000)
    def encode_single(self, text: str) -> np.ndarray:
        """Encode a single text string."""
        return self.model.encode(text, normalize_embeddings=True)
    
    def encode_batch(self, texts: List[str]) -> np.ndarray:
        """Encode multiple texts efficiently."""
        return self.model.encode(texts, normalize_embeddings=True)
    
    def encode_query(self, query: str) -> np.ndarray:
        """Encode a query (search query)."""
        return self.encode_single(query)
    
    def encode_assessment(self, assessment: dict) -> np.ndarray:
        """Create a rich text representation of an assessment for embedding."""
        text_parts = [
            assessment.get('name', ''),
            assessment.get('description', ''),
            ' '.join(assessment.get('skills', [])),
            ' '.join(assessment.get('tags', [])),
            assessment.get('test_type', '')
        ]
        combined_text = ' | '.join(filter(None, text_parts))
        return self.encode_single(combined_text)


# Singleton instance
_embedding_service = None

def get_embedding_service() -> EmbeddingService:
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
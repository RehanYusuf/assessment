from typing import List, Dict, Any, Optional
import asyncio

from .vector_store import get_vector_store
from .reranker import get_reranker
from ..agent.prompts.validation import validate_assessment_relevance


class RAGPipeline:
    """Complete RAG pipeline for assessment retrieval."""
    
    def __init__(self):
        self.vector_store = get_vector_store()
        self.reranker = get_reranker()
        
    async def retrieve(
        self,
        query: str,
        test_type_filter: Optional[str] = None,
        min_duration: Optional[int] = None,
        skills: Optional[List[str]] = None,
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """Retrieve relevant assessments based on query."""
        # Build filters
        filters = {}
        if test_type_filter:
            filters['test_type'] = test_type_filter
        if min_duration:
            filters['min_duration'] = min_duration
            
        # Initial retrieval
        candidates = self.vector_store.search(
            query=query,
            k=20,
            filters=filters if filters else None
        )
        
        # Extract assessments from tuples
        candidate_assessments = [c[0] for c in candidates if c[1] > 0.5]
        
        if not candidate_assessments:
            return []
            
        # Rerank
        reranked = await self.reranker.rerank(query, candidate_assessments, top_k)
        
        # Validate to prevent hallucinations
        validated = []
        for assessment, score in reranked:
            if validate_assessment_relevance(assessment, query):
                assessment['relevance_score'] = score
                validated.append(assessment)
                
        return validated[:top_k]
    
    async def search_by_skills(self, skills: List[str], top_k: int = 10) -> List[Dict[str, Any]]:
        """Search assessments by specific skills."""
        query = f"Assessments testing skills: {' '.join(skills)}"
        return await self.retrieve(query, top_k=top_k)
    
    async def search_by_job_title(self, job_title: str, top_k: int = 10) -> List[Dict[str, Any]]:
        """Search assessments relevant for a job title."""
        query = f"Assessments for {job_title} role including relevant skills and competencies"
        return await self.retrieve(query, top_k=top_k)


def get_rag_pipeline() -> RAGPipeline:
    return RAGPipeline()
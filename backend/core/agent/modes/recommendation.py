from typing import List, Dict, Any
from .base import AgentMode
from ....api.models.response import ChatResponse
from ....core.rag.pipeline import get_rag_pipeline
from ....services.llm_service import get_llm_service


class RecommendationMode(AgentMode):
    """Mode for generating assessment recommendations."""
    
    RECOMMENDATION_PROMPT = """You are a recruitment assistant. Based on the user's needs, provide recommendations.

User needs: {query}
Retrieved assessments: {assessments}

Provide a helpful response that:
1. Briefly acknowledges the user's requirements
2. Lists the most relevant SHL assessments
3. Explains why each assessment matches their needs (1 sentence each)
4. Suggests next steps if needed

Keep response under 250 words. Be specific and helpful.
DO NOT invent assessments not in the retrieved list.
DO NOT provide URLs that aren't from SHL."""
    
    def __init__(self):
        super().__init__()
        self.rag = get_rag_pipeline()
        self.llm = get_llm_service()
        
    async def process(
        self,
        message: str,
        history: List[Dict[str, str]],
        extracted_intent: Dict[str, Any]
    ) -> ChatResponse:
        # Extract filters
        test_type = extracted_intent.get('test_type_preference')
        job_title = extracted_intent.get('job_title')
        skills = extracted_intent.get('skills', [])
        
        # Build search query
        search_query = message
        if job_title:
            search_query = f"{job_title} role assessment. {message}"
        if skills:
            search_query = f"Skills: {', '.join(skills)}. {search_query}"
            
        # Retrieve assessments
        assessments = await self.rag.retrieve(
            query=search_query,
            test_type_filter=test_type,
            top_k=10
        )
        
        if not assessments:
            return ChatResponse(
                reply="I couldn't find specific assessments matching your criteria. Could you provide more details about the role, required skills, or experience level?",
                recommendations=[],
                end_of_conversation=False
            )
            
        # Generate response
        assessments_text = "\n".join([
            f"- {a.get('name')}: {a.get('description', '')[:100]} (Test type: {a.get('test_type')})"
            for a in assessments[:5]
        ])
        
        prompt = self.RECOMMENDATION_PROMPT.format(
            query=message,
            assessments=assessments_text
        )
        
        reply = await self.llm.chat_completion([
            {"role": "system", "content": "You are a helpful recruitment assistant specializing in SHL assessments."},
            {"role": "user", "content": prompt}
        ])
        
        return ChatResponse(
            reply=reply,
            recommendations=self._to_recommendations(assessments),
            end_of_conversation=False
        )
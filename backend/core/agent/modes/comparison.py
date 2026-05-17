from typing import List, Dict, Any
from .base import AgentMode
from ....api.models.response import ChatResponse
from ....core.rag.pipeline import get_rag_pipeline
from ....services.llm_service import get_llm_service


class ComparisonMode(AgentMode):
    """Mode for comparing assessments."""
    
    COMPARISON_PROMPT = """Compare these SHL assessments for the user.

Assessments to compare:
{assessments}

User query: {query}

Provide a comparison table with:
- Assessment name
- Duration
- Test type
- Key skills measured
- Best for

Keep response concise (under 200 words)."""
    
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
        # Extract assessment names from message
        import re
        assessment_names = re.findall(r'"([^"]+)"|([A-Z][a-z]+ \d+[a-z]?)', message)
        assessment_names = [n[0] or n[1] for n in assessment_names if n[0] or n[1]]
        
        # Search for each assessment
        assessments = []
        for name in assessment_names[:3]:  # Max 3 comparisons
            results = await self.rag.retrieve(query=name, top_k=1)
            if results:
                assessments.append(results[0])
                
        if len(assessments) < 2:
            return ChatResponse(
                reply="I need at least 2 assessments to compare. Please specify assessment names like 'Java 8 (New)' and 'OPQ32r'.",
                recommendations=[],
                end_of_conversation=False
            )
            
        # Generate comparison
        assessments_text = "\n\n".join([
            f"### {a.get('name')}\n- Duration: {a.get('duration', 'N/A')} min\n- Type: {a.get('test_type')}\n- Skills: {', '.join(a.get('skills', [])[:3])}\n- Description: {a.get('description', '')[:150]}"
            for a in assessments
        ])
        
        prompt = self.COMPARISON_PROMPT.format(
            assessments=assessments_text,
            query=message
        )
        
        reply = await self.llm.chat_completion([
            {"role": "system", "content": "You are an expert at comparing talent assessments."},
            {"role": "user", "content": prompt}
        ])
        
        return ChatResponse(
            reply=reply,
            recommendations=self._to_recommendations(assessments),
            end_of_conversation=False
        )
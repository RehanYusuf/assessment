from typing import List, Dict, Any
from .base import AgentMode
from ....api.models.response import ChatResponse
from ....core.rag.pipeline import get_rag_pipeline
from ....services.llm_service import get_llm_service


class ClarificationMode(AgentMode):
    """Mode for asking clarifying questions."""
    
    CLARIFICATION_PROMPT = """You are a recruitment assistant helping find SHL assessments.
    
The user's query is vague or missing critical information. Ask ONLY ONE clarifying question to understand:
- What job role or position they're hiring for
- What specific skills or competencies are needed
- What experience level (entry/mid/senior/executive)
- Preferred test type (Technical, Personality, Cognitive, etc.)

Be concise and helpful. Do NOT recommend assessments yet.
Current query: {query}
Missing info: {missing_info}
Conversation history: {history}

Ask ONE clear question:"""
    
    def __init__(self):
        super().__init__()
        self.llm = get_llm_service()
        
    async def process(
        self,
        message: str,
        history: List[Dict[str, str]],
        extracted_intent: Dict[str, Any]
    ) -> ChatResponse:
        missing_info = extracted_intent.get('missing_info', ['job title', 'skills'])
        
        prompt = self.CLARIFICATION_PROMPT.format(
            query=message,
            missing_info=", ".join(missing_info),
            history=str(history[-3:]) if history else "None"
        )
        
        reply = await self.llm.chat_completion([
            {"role": "system", "content": "You are a helpful recruitment assistant."},
            {"role": "user", "content": prompt}
        ])
        
        return ChatResponse(
            reply=reply,
            recommendations=[],
            end_of_conversation=False
        )
from typing import List, Dict, Any
from .modes.clarification import ClarificationMode
from .modes.recommendation import RecommendationMode
from .modes.refinement import RefinementMode
from .modes.comparison import ComparisonMode
from .modes.refusal import RefusalMode
from ...services.llm_service import get_llm_service
from ...api.models.response import ChatResponse
from ...config import settings


class AgentOrchestrator:
    """Orchestrates different agent modes based on intent."""
    
    def __init__(self):
        self.llm = get_llm_service()
        self.modes = {
            "clarify_needs": ClarificationMode(),
            "request_recommendations": RecommendationMode(),
            "refine_previous": RefinementMode(),
            "compare_assessments": ComparisonMode(),
            "off_topic": RefusalMode(),
            "prompt_injection": RefusalMode()
        }
        self.conversation_state = {}
        
    async def process_message(
        self,
        message: str,
        history: List[Dict[str, str]]
    ) -> ChatResponse:
        """Process user message and return appropriate response."""
        # Check turn count
        if len(history) >= settings.MAX_CONVERSATION_TURNS:
            return ChatResponse(
                reply="We've reached the maximum conversation length. Here's what I found. Please start a new conversation for more recommendations.",
                recommendations=[],
                end_of_conversation=True
            )
            
        # Extract intent
        intent = await self.llm.extract_intent(message, history)
        mode_name = intent.get('intent', 'clarify_needs')
        
        # Get appropriate mode
        mode = self.modes.get(mode_name, self.modes['clarify_needs'])
        
        # Process with mode
        response = await mode.process(message, history, intent)
        
        # Validate schema compliance
        if len(response.recommendations) > 10:
            response.recommendations = response.recommendations[:10]
            
        return response


# Singleton
_agent = None

def get_agent() -> AgentOrchestrator:
    global _agent
    if _agent is None:
        _agent = AgentOrchestrator()
    return _agent
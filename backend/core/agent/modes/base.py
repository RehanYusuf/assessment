from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from ....api.models.response import ChatResponse, Recommendation


class AgentMode(ABC):
    """Base class for agent modes."""
    
    def __init__(self):
        self.context = {}
        
    @abstractmethod
    async def process(
        self,
        message: str,
        history: List[Dict[str, str]],
        extracted_intent: Dict[str, Any]
    ) -> ChatResponse:
        """Process message in this mode."""
        pass
        
    def _to_recommendations(self, assessments: List[Dict]) -> List[Recommendation]:
        """Convert assessments to recommendation format."""
        return [
            Recommendation(
                name=a.get('name', 'Unknown'),
                url=a.get('url', '#'),
                test_type=a.get('test_type', 'K')
            )
            for a in assessments[:10]
        ]
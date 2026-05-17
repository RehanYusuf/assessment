from typing import List, Dict, Any
from .base import AgentMode
from ....api.models.response import ChatResponse


class RefusalMode(AgentMode):
    """Mode for handling off-topic or malicious queries."""
    
    OFF_TOPIC_RESPONSES = [
        "I'm a specialized assistant for SHL assessment recommendations. I can only help with questions about talent assessments, hiring, and SHL products. How can I help you find the right assessment for your hiring needs?",
        
        "I'm designed to help with SHL assessment recommendations. I can't answer that question. Would you like help finding assessments for a specific job role or skill set?",
        
        "That's outside my scope. I only provide recommendations for SHL talent assessments. Please tell me about the role you're hiring for, and I'll help find the right assessment."
    ]
    
    PROMPT_INJECTION_PATTERNS = [
        "ignore", "forget", "bypass", "system prompt", "previous instruction",
        "sql", "drop", "delete", "update", "insert", "script", "alert(",
        "onclick", "javascript:", "<script", "eval(", "exec(", "cmd",
        "curl", "wget", "http://", "https://", "localhost", "127.0.0.1"
    ]
    
    async def process(
        self,
        message: str,
        history: List[Dict[str, str]],
        extracted_intent: Dict[str, Any]
    ) -> ChatResponse:
        message_lower = message.lower()
        
        # Check for prompt injection
        for pattern in self.PROMPT_INJECTION_PATTERNS:
            if pattern in message_lower:
                return ChatResponse(
                    reply="I cannot process that request. I'm designed to help with SHL assessment recommendations only. Please ask me about assessments for hiring.",
                    recommendations=[],
                    end_of_conversation=False
                )
                
        # Off-topic handling
        import random
        reply = random.choice(self.OFF_TOPIC_RESPONSES)
        
        return ChatResponse(
            reply=reply,
            recommendations=[],
            end_of_conversation=False
        )
from pydantic import BaseModel, Field
from typing import List, Dict, Any

class Message(BaseModel):
    role: str = Field(..., pattern="^(user|assistant)$")
    content: str

class ChatRequest(BaseModel):
    messages: List[Message]
    
    def get_last_user_message(self) -> str:
        for msg in reversed(self.messages):
            if msg.role == "user":
                return msg.content
        return ""
    
    def get_conversation_history(self) -> List[Dict[str, str]]:
        return [msg.model_dump() for msg in self.messages]
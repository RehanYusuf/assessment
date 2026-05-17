from pydantic import BaseModel, Field
from typing import List, Optional

class Recommendation(BaseModel):
    name: str
    url: str
    test_type: str

class ChatResponse(BaseModel):
    reply: str
    recommendations: List[Recommendation] = Field(default_factory=list)
    end_of_conversation: bool = False
    
    class Config:
        json_schema_extra = {
            "example": {
                "reply": "Based on your needs, here are 5 assessments...",
                "recommendations": [
                    {"name": "Java 8 (New)", "url": "https://...", "test_type": "K"}
                ],
                "end_of_conversation": False
            }
        }
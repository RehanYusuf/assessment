from pydantic import BaseModel, Field, HttpUrl
from typing import List, Optional
from enum import Enum

class TestType(str, Enum):
    ABILITY_APTITUDE = "A"
    BIODATA_SITUATIONAL = "B"
    COMPETENCIES = "C"
    DEVELOPMENT_360 = "D"
    ASSESSMENT_EXERCISES = "E"
    KNOWLEDGE_SKILLS = "K"
    PERSONALITY_BEHAVIOR = "P"
    SIMULATIONS = "S"

class Assessment(BaseModel):
    id: str
    name: str
    url: HttpUrl
    description: str
    duration: Optional[int] = None  # in minutes
    test_type: TestType
    skills: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    languages: List[str] = Field(default_factory=lambda: ["English"])
    remote_testing: bool = True
    adaptive_support: bool = False
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "java-8-new",
                "name": "Java 8 (New)",
                "url": "https://www.shl.com/...",
                "description": "Assesses Java 8 programming skills",
                "duration": 60,
                "test_type": "K",
                "skills": ["Java", "OOP", "Streams"],
                "tags": ["programming", "backend"]
            }
        }
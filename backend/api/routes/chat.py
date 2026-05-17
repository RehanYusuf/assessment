from fastapi import APIRouter, HTTPException
from typing import Dict, Any
import time

from ..models.request import ChatRequest
from ..models.response import ChatResponse
from ...core.agent.orchestrator import get_agent
from ...config import settings

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> Dict[str, Any]:
    """Process chat message and return response."""
    start_time = time.time()
    
    try:
        # Validate request
        if not request.messages:
            raise HTTPException(status_code=400, detail="Messages cannot be empty")
            
        last_message = request.messages[-1]
        if last_message.role != "user":
            raise HTTPException(status_code=400, detail="Last message must be from user")
            
        # Process with agent
        agent = get_agent()
        response = await agent.process_message(
            message=last_message.content,
            history=[m.model_dump() for m in request.messages[:-1]]
        )
        
        # Check latency
        elapsed = time.time() - start_time
        if elapsed > 30:
            print(f"Warning: Request took {elapsed:.2f}s (exceeds 30s limit)")
            
        return response.model_dump()
        
    except Exception as e:
        print(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))
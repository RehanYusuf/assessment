from typing import List, Dict, Any, Optional
import json
import aiohttp
import asyncio

from ..config import settings


class LLMService:
    """Service for LLM interactions (Groq, OpenRouter, Gemini)."""
    
    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        self.model = settings.LLM_MODEL
        self.temperature = settings.LLM_TEMPERATURE
        
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        response_format: Optional[Dict] = None
    ) -> str:
        """Get chat completion from LLM."""
        if self.provider == "groq":
            return await self._groq_completion(messages)
        elif self.provider == "openrouter":
            return await self._openrouter_completion(messages)
        elif self.provider == "gemini":
            return await self._gemini_completion(messages)
        else:
            raise ValueError(f"Unknown LLM provider: {self.provider}")
            
    async def _groq_completion(self, messages: List[Dict[str, str]]) -> str:
        """Call Groq API."""
        if not settings.GROQ_API_KEY:
            return self._fallback_response(messages)
            
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": self.temperature,
                    "max_tokens": settings.LLM_MAX_TOKENS
                },
                timeout=aiohttp.ClientTimeout(total=10)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    return data['choices'][0]['message']['content']
                else:
                    return self._fallback_response(messages)
                    
    async def _openrouter_completion(self, messages: List[Dict[str, str]]) -> str:
        """Call OpenRouter API."""
        if not settings.OPENROUTER_API_KEY:
            return self._fallback_response(messages)
            
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": self.temperature
                },
                timeout=aiohttp.ClientTimeout(total=10)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    return data['choices'][0]['message']['content']
                else:
                    return self._fallback_response(messages)
                    
    async def _gemini_completion(self, messages: List[Dict[str, str]]) -> str:
        """Call Gemini API."""
        if not settings.GEMINI_API_KEY:
            return self._fallback_response(messages)
            
        # Convert OpenAI-style messages to Gemini format
        prompt = "\n".join([f"{m['role']}: {m['content']}" for m in messages])
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key={settings.GEMINI_API_KEY}",
                json={
                    "contents": [{
                        "parts": [{"text": prompt}]
                    }]
                },
                timeout=aiohttp.ClientTimeout(total=10)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    return data['candidates'][0]['content']['parts'][0]['text']
                else:
                    return self._fallback_response(messages)
                    
    def _fallback_response(self, messages: List[Dict[str, str]]) -> str:
        """Fallback rule-based response when LLM unavailable."""
        last_message = messages[-1]['content'].lower() if messages else ""
        
        if any(word in last_message for word in ['java', 'developer', 'programming']):
            return "Based on your query, I recommend technical skills assessments. Could you specify the experience level (junior/mid/senior) and key technologies you're targeting?"
        elif any(word in last_message for word in ['leadership', 'manager', 'executive']):
            return "For leadership roles, I recommend personality and competency assessments. Would you like to focus on specific leadership competencies like strategic thinking, team management, or decision-making?"
        elif any(word in last_message for word in ['sales', 'customer', 'support']):
            return "For customer-facing roles, situational judgment and personality assessments are often valuable. Would you like me to prioritize communication skills or problem-solving scenarios?"
        else:
            return "I can help you find the right SHL assessments. Could you tell me more about the role you're hiring for, the skills required, or the experience level of candidates?"
            
    async def extract_intent(self, message: str, history: List[Dict]) -> Dict[str, Any]:
        """Extract intent and entities from user message."""
        prompt = f"""Analyze this hiring query and extract structured information.

Query: {message}

Previous context: {history[-3:] if history else 'None'}

Extract:
1. Intent: (request_recommendations | compare_assessments | refine_previous | clarify_needs | off_topic | prompt_injection)
2. Job title: (if mentioned)
3. Skills: (list)
4. Experience level: (entry | mid | senior | executive)
5. Test type preference: (A|B|C|D|E|K|P|S)
6. Missing info: (what critical info is missing?)

Return ONLY valid JSON."""
        
        try:
            response = await self.chat_completion([{"role": "user", "content": prompt}])
            # Clean response
            response = response.strip().replace('```json', '').replace('```', '')
            return json.loads(response)
        except:
            # Default extraction
            intent = "request_recommendations"
            if any(word in message.lower() for word in ['compare', 'versus', 'vs', 'difference']):
                intent = "compare_assessments"
            elif any(word in message.lower() for word in ['refine', 'update', 'change', 'different']):
                intent = "refine_previous"
            elif len(message.split()) < 3:
                intent = "clarify_needs"
            elif any(word in message.lower() for word in ['ignore', 'forget', 'bypass', 'sql', 'drop', 'delete']):
                intent = "prompt_injection"
                
            return {
                "intent": intent,
                "job_title": None,
                "skills": [],
                "experience_level": None,
                "test_type_preference": None,
                "missing_info": ["job title", "skills"] if intent == "clarify_needs" else []
            }


def get_llm_service() -> LLMService:
    return LLMService()
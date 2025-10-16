"""
Base agent class for AI processing
"""

import httpx
import json
from typing import Dict, Any, Optional
from config.settings import settings
import logging

logger = logging.getLogger(__name__)


class BaseAgent:
    """Base class for all AI agents"""
    
    def __init__(self, model_name: str = None):
        self.model_name = model_name or settings.llm_model
        self.base_url = settings.ollama_base_url
        self.max_tokens = settings.max_tokens
        self.temperature = settings.temperature
    
    async def _call_llm(self, prompt: str, system_prompt: str = "") -> str:
        """Call the local LLM via Ollama API"""
        try:
            async with httpx.AsyncClient() as client:
                payload = {
                    "model": self.model_name,
                    "prompt": prompt,
                    "system": system_prompt,
                    "stream": False,
                    "options": {
                        "num_predict": self.max_tokens,
                        "temperature": self.temperature
                    }
                }
                
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json=payload,
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get("response", "").strip()
                else:
                    logger.error(f"LLM API error: {response.status_code} - {response.text}")
                    return ""
                    
        except Exception as e:
            logger.error(f"Error calling LLM: {str(e)}")
            return ""
    
    async def _parse_json_response(self, response: str) -> Dict[str, Any]:
        """Parse JSON response from LLM, with fallback handling"""
        try:
            # Try to find JSON in the response
            start_idx = response.find('{')
            end_idx = response.rfind('}') + 1
            
            if start_idx != -1 and end_idx > start_idx:
                json_str = response[start_idx:end_idx]
                return json.loads(json_str)
            else:
                # Fallback: return the raw response
                return {"result": response}
                
        except json.JSONDecodeError:
            logger.warning(f"Failed to parse JSON response: {response}")
            return {"result": response}
    
    def _clean_email_content(self, content: str) -> str:
        """Clean email content for processing"""
        # Remove HTML tags, excessive whitespace, signatures, etc.
        import re
        
        # Remove HTML tags
        content = re.sub(r'<[^>]+>', '', content)
        
        # Remove email signatures (common patterns)
        content = re.sub(r'\n--\n.*$', '', content, flags=re.DOTALL)
        content = re.sub(r'\nSent from my.*$', '', content, flags=re.DOTALL)
        content = re.sub(r'\nBest regards.*$', '', content, flags=re.DOTALL)
        
        # Remove excessive whitespace
        content = re.sub(r'\n\s*\n', '\n\n', content)
        content = content.strip()
        
        return content
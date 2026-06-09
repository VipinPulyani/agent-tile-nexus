"""
Email auto-reply generation agent using local LLM
"""

from .base_agent import BaseAgent
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class ReplyAgent(BaseAgent):
    """Agent for generating suggested email replies"""
    
    def __init__(self):
        super().__init__()
    
    async def generate_reply(
        self, 
        sender: str, 
        subject: str, 
        body: str, 
        user_name: str = "User",
        reply_type: str = "professional"
    ) -> str:
        """
        Generate a suggested reply to an email
        
        Args:
            sender: Original email sender
            subject: Original email subject
            body: Original email body
            user_name: Name of the user sending the reply
            reply_type: Type of reply (professional, casual, brief)
            
        Returns:
            String containing suggested reply text
        """
        
        # Clean the email content
        cleaned_body = self._clean_email_content(body)
        
        # Truncate body if too long
        if len(cleaned_body) > 2000:
            cleaned_body = cleaned_body[:2000] + "..."
        
        # Determine reply tone based on type
        tone_instructions = {
            "professional": "formal, polite, and business-appropriate",
            "casual": "friendly and conversational but still respectful", 
            "brief": "concise and to-the-point while remaining polite"
        }
        
        tone = tone_instructions.get(reply_type, "professional and polite")
        
        system_prompt = f"""You are an expert email assistant. Generate appropriate email replies that are {tone}.

Guidelines:
- Always be respectful and courteous
- Address the main points from the original email
- Keep replies concise but complete
- Use appropriate greetings and closings
- If the email requires action, acknowledge it
- If it's informational, show appreciation
- If it's a request, provide a helpful response
- Include next steps when appropriate
- Sign with the user's name

Common reply patterns:
- Acknowledgment: "Thank you for your email..."
- Information request: "I'd be happy to help with..."
- Meeting request: "I'm available at..."
- Follow-up: "I'll get back to you by..."
- Appreciation: "Thank you for bringing this to my attention..."

Respond with just the reply text, no JSON or extra formatting."""

        prompt = f"""Generate a reply to this email:

From: {sender}
Subject: {subject}

Original message:
{cleaned_body}

Generate a {reply_type} reply from {user_name}:"""

        try:
            response = await self._call_llm(prompt, system_prompt)
            
            # Clean up the response
            reply = response.strip()
            
            # Remove any JSON formatting if present
            if reply.startswith('{') and reply.endswith('}'):
                try:
                    import json
                    parsed = json.loads(reply)
                    reply = parsed.get("reply", reply)
                except:
                    pass
            
            # Remove quotes if wrapped
            if reply.startswith('"') and reply.endswith('"'):
                reply = reply[1:-1]
            
            # Ensure proper greeting if missing
            if not any(greeting in reply.lower()[:50] for greeting in ['hi', 'hello', 'dear', 'thank']):
                sender_name = sender.split('@')[0].replace('.', ' ').title()
                reply = f"Hi {sender_name},\n\n{reply}"
            
            # Ensure proper closing if missing
            if not any(closing in reply.lower()[-100:] for closing in ['best', 'regards', 'sincerely', 'thanks']):
                reply += f"\n\nBest regards,\n{user_name}"
            
            # Limit length
            if len(reply) > 1000:
                # Try to truncate at sentence boundary
                sentences = reply.split('. ')
                truncated = ""
                for sentence in sentences:
                    if len(truncated + sentence) > 900:
                        break
                    truncated += sentence + ". "
                
                if truncated:
                    reply = truncated.rstrip() + f"\n\nBest regards,\n{user_name}"
                else:
                    reply = reply[:900] + "...\n\nBest regards,\n{user_name}"
            
            logger.info(f"Generated reply of {len(reply)} characters")
            return reply
            
        except Exception as e:
            logger.error(f"Error in reply generation: {str(e)}")
            return f"Thank you for your email. I'll review this and get back to you soon.\n\nBest regards,\n{user_name}"
    
    async def generate_quick_replies(self, sender: str, subject: str, body: str) -> list:
        """
        Generate multiple quick reply options
        
        Args:
            sender: Original email sender
            subject: Original email subject  
            body: Original email body
            
        Returns:
            List of quick reply options
        """
        
        # Clean the email content
        cleaned_body = self._clean_email_content(body)
        
        system_prompt = """Generate 3 different quick reply options for this email:

1. Acknowledgment - Brief acknowledgment that you received the email
2. Positive response - Agreeable/helpful response
3. Request for more info - Polite request for clarification or additional details

Each reply should be 1-2 sentences maximum. Format as a simple list without numbers or bullets."""

        prompt = f"""Generate quick replies for:

From: {sender}
Subject: {subject}

Message:
{cleaned_body[:1000]}

Three quick reply options:"""

        try:
            response = await self._call_llm(prompt, system_prompt)
            
            # Parse the response into separate replies
            lines = [line.strip() for line in response.split('\n') if line.strip()]
            
            # Filter out numbering, bullets, etc.
            replies = []
            for line in lines:
                # Remove common prefixes
                line = line.lstrip('123456789.-• ')
                if len(line) > 10 and len(line) < 200:  # Reasonable length
                    replies.append(line)
            
            # Ensure we have at least some replies
            if not replies:
                replies = [
                    "Thank you for your email. I'll review this and get back to you.",
                    "I appreciate you reaching out. Let me look into this.",
                    "Could you provide more details about this request?"
                ]
            
            # Limit to 3 replies
            return replies[:3]
            
        except Exception as e:
            logger.error(f"Error generating quick replies: {str(e)}")
            return [
                "Thank you for your email.",
                "I'll look into this and get back to you.",
                "Could you provide more information?"
            ]
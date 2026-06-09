"""
Email summarization agent using local LLM
"""

from .base_agent import BaseAgent
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class SummarizationAgent(BaseAgent):
    """Agent for generating email summaries"""
    
    def __init__(self):
        super().__init__()
    
    async def summarize_email(self, sender: str, subject: str, body: str, max_length: int = 200) -> str:
        """
        Generate a concise summary of an email
        
        Args:
            sender: Email sender address
            subject: Email subject line
            body: Email body content
            max_length: Maximum length of summary in characters
            
        Returns:
            String summary of the email
        """
        
        # Clean the email content
        cleaned_body = self._clean_email_content(body)
        
        # Truncate body if too long
        if len(cleaned_body) > 3000:
            cleaned_body = cleaned_body[:3000] + "..."
        
        system_prompt = f"""You are an expert email summarizer. Create concise, informative summaries of emails in 1-2 sentences (max {max_length} characters).

Guidelines:
- Focus on the main purpose/request/information
- Include key action items or deadlines if present
- Mention important details like dates, names, amounts
- Use clear, professional language
- Avoid unnecessary words or filler
- If it's a meeting invite, mention date/time
- If it's a request, mention what's being asked
- If it's informational, mention the key facts

Examples:
- "Meeting request for project review on Friday 2pm in conference room A"
- "Invoice #12345 for $500 due by March 15th, payment instructions included"
- "Weekly newsletter with industry updates and new product announcements"
- "Customer complaint about delayed delivery, requesting refund or replacement"

Respond with just the summary text, no JSON or extra formatting."""

        prompt = f"""Summarize this email in 1-2 sentences:

From: {sender}
Subject: {subject}

Body:
{cleaned_body}

Summary:"""

        try:
            response = await self._call_llm(prompt, system_prompt)
            
            # Clean up the response
            summary = response.strip()
            
            # Remove any JSON formatting if present
            if summary.startswith('{') and summary.endswith('}'):
                try:
                    import json
                    parsed = json.loads(summary)
                    summary = parsed.get("summary", summary)
                except:
                    pass
            
            # Remove quotes if wrapped
            if summary.startswith('"') and summary.endswith('"'):
                summary = summary[1:-1]
            
            # Truncate if too long
            if len(summary) > max_length:
                summary = summary[:max_length-3] + "..."
            
            # Ensure it's not empty
            if not summary:
                summary = f"Email from {sender} regarding: {subject[:50]}..."
            
            logger.info(f"Generated summary: {summary[:50]}...")
            return summary
            
        except Exception as e:
            logger.error(f"Error in email summarization: {str(e)}")
            return f"Email from {sender} regarding: {subject[:50]}..."
    
    async def summarize_thread(self, emails: list, max_length: int = 300) -> str:
        """
        Summarize an entire email thread
        
        Args:
            emails: List of emails in chronological order
            max_length: Maximum length of thread summary
            
        Returns:
            String summary of the entire thread
        """
        
        if not emails:
            return "Empty email thread"
        
        if len(emails) == 1:
            return await self.summarize_email(
                emails[0].get("sender", ""),
                emails[0].get("subject", ""),
                emails[0].get("body", ""),
                max_length
            )
        
        # Create thread context
        thread_context = f"Email thread with {len(emails)} messages:\n\n"
        
        for i, email in enumerate(emails[:5]):  # Limit to first 5 emails
            sender = email.get("sender", "Unknown")
            subject = email.get("subject", "No subject")
            body = self._clean_email_content(email.get("body", ""))
            
            # Truncate individual email bodies
            if len(body) > 500:
                body = body[:500] + "..."
            
            thread_context += f"Message {i+1} from {sender}:\nSubject: {subject}\n{body}\n\n"
        
        system_prompt = f"""You are summarizing an email thread. Create a concise summary (max {max_length} characters) that captures:

- The main topic/purpose of the conversation
- Key decisions or outcomes
- Any action items or next steps
- Important participants

Focus on the overall flow and conclusion rather than individual messages."""

        prompt = f"""Summarize this email thread:

{thread_context}

Thread Summary:"""

        try:
            response = await self._call_llm(prompt, system_prompt)
            summary = response.strip()
            
            # Clean and truncate
            if len(summary) > max_length:
                summary = summary[:max_length-3] + "..."
            
            if not summary:
                first_email = emails[0]
                summary = f"Thread started by {first_email.get('sender', 'Unknown')} about {first_email.get('subject', 'Unknown topic')}"
            
            return summary
            
        except Exception as e:
            logger.error(f"Error in thread summarization: {str(e)}")
            first_email = emails[0]
            return f"Thread with {len(emails)} messages about {first_email.get('subject', 'Unknown topic')}"
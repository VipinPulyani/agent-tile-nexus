"""
Email categorization agent using local LLM
"""

from .base_agent import BaseAgent
from app.models.email import EmailCategory
from typing import Tuple
import logging

logger = logging.getLogger(__name__)


class CategorizationAgent(BaseAgent):
    """Agent for categorizing emails into predefined categories"""
    
    def __init__(self):
        super().__init__()
        self.categories = [category.value for category in EmailCategory]
    
    async def categorize_email(self, sender: str, subject: str, body: str) -> Tuple[EmailCategory, float]:
        """
        Categorize an email and return category with confidence score
        
        Args:
            sender: Email sender address
            subject: Email subject line
            body: Email body content
            
        Returns:
            Tuple of (category, confidence_score)
        """
        
        # Clean the email content
        cleaned_body = self._clean_email_content(body)
        
        # Truncate body if too long
        if len(cleaned_body) > 2000:
            cleaned_body = cleaned_body[:2000] + "..."
        
        system_prompt = f"""You are an expert email classifier. Classify emails into one of these categories: {', '.join(self.categories)}.

Rules:
- work: Professional emails, meetings, projects, business communications
- personal: Family, friends, personal matters
- urgent: Time-sensitive emails requiring immediate attention
- promotion: Marketing, sales, advertisements, offers
- spam: Unwanted, suspicious, or junk emails
- newsletter: Subscriptions, updates, news digests
- finance: Banking, payments, invoices, financial statements
- social: Social media notifications, community updates
- other: Anything that doesn't fit above categories

Respond with JSON format: {"category": "category_name", "confidence": 0.95, "reasoning": "brief explanation"}"""

        prompt = f"""Classify this email:

From: {sender}
Subject: {subject}

Body:
{cleaned_body}

Classify this email and provide your confidence score (0.0 to 1.0)."""

        try:
            response = await self._call_llm(prompt, system_prompt)
            result = await self._parse_json_response(response)
            
            category_str = result.get("category", "other").lower()
            confidence = float(result.get("confidence", 0.5))
            
            # Validate category
            try:
                category = EmailCategory(category_str)
            except ValueError:
                logger.warning(f"Invalid category '{category_str}', defaulting to 'other'")
                category = EmailCategory.OTHER
                confidence = 0.3
            
            # Ensure confidence is in valid range
            confidence = max(0.0, min(1.0, confidence))
            
            logger.info(f"Categorized email as {category.value} with confidence {confidence}")
            return category, confidence
            
        except Exception as e:
            logger.error(f"Error in email categorization: {str(e)}")
            return EmailCategory.OTHER, 0.1
    
    async def batch_categorize(self, emails: list) -> list:
        """Categorize multiple emails in batch"""
        results = []
        
        for email in emails:
            category, confidence = await self.categorize_email(
                email.get("sender", ""),
                email.get("subject", ""),
                email.get("body", "")
            )
            results.append({
                "email_id": email.get("id"),
                "category": category,
                "confidence": confidence
            })
        
        return results
"""
Email sentiment analysis agent using local LLM
"""

from .base_agent import BaseAgent
from app.models.email import SentimentType
from typing import Tuple
import logging

logger = logging.getLogger(__name__)


class SentimentAgent(BaseAgent):
    """Agent for analyzing email sentiment"""
    
    def __init__(self):
        super().__init__()
    
    async def analyze_sentiment(self, sender: str, subject: str, body: str) -> Tuple[SentimentType, float]:
        """
        Analyze email sentiment and return sentiment type with confidence score
        
        Args:
            sender: Email sender address
            subject: Email subject line  
            body: Email body content
            
        Returns:
            Tuple of (sentiment, sentiment_score)
        """
        
        # Clean the email content
        cleaned_body = self._clean_email_content(body)
        
        # Truncate body if too long
        if len(cleaned_body) > 2000:
            cleaned_body = cleaned_body[:2000] + "..."
        
        system_prompt = """You are an expert sentiment analyzer. Analyze the emotional tone of emails and classify them as:

- positive: Happy, grateful, excited, appreciative, friendly, enthusiastic
- neutral: Informational, factual, professional, routine, matter-of-fact
- negative: Angry, frustrated, disappointed, complaining, urgent problems, criticism

Consider:
- Word choice and tone
- Punctuation and capitalization
- Context and intent
- Urgency indicators
- Emotional expressions

Respond with JSON format: {"sentiment": "positive/neutral/negative", "score": 0.85, "reasoning": "brief explanation"}

Score interpretation:
- 0.0-0.3: Strongly negative
- 0.3-0.4: Moderately negative  
- 0.4-0.6: Neutral
- 0.6-0.7: Moderately positive
- 0.7-1.0: Strongly positive"""

        prompt = f"""Analyze the sentiment of this email:

From: {sender}
Subject: {subject}

Body:
{cleaned_body}

What is the emotional tone and sentiment score (0.0 to 1.0)?"""

        try:
            response = await self._call_llm(prompt, system_prompt)
            result = await self._parse_json_response(response)
            
            sentiment_str = result.get("sentiment", "neutral").lower()
            score = float(result.get("score", 0.5))
            
            # Validate sentiment
            try:
                sentiment = SentimentType(sentiment_str)
            except ValueError:
                logger.warning(f"Invalid sentiment '{sentiment_str}', defaulting to 'neutral'")
                sentiment = SentimentType.NEUTRAL
                score = 0.5
            
            # Ensure score is in valid range
            score = max(0.0, min(1.0, score))
            
            # Validate score matches sentiment
            if sentiment == SentimentType.POSITIVE and score < 0.6:
                score = 0.7
            elif sentiment == SentimentType.NEGATIVE and score > 0.4:
                score = 0.3
            elif sentiment == SentimentType.NEUTRAL and (score < 0.4 or score > 0.6):
                score = 0.5
            
            logger.info(f"Analyzed sentiment as {sentiment.value} with score {score}")
            return sentiment, score
            
        except Exception as e:
            logger.error(f"Error in sentiment analysis: {str(e)}")
            return SentimentType.NEUTRAL, 0.5
    
    async def batch_analyze_sentiment(self, emails: list) -> list:
        """Analyze sentiment for multiple emails in batch"""
        results = []
        
        for email in emails:
            sentiment, score = await self.analyze_sentiment(
                email.get("sender", ""),
                email.get("subject", ""),
                email.get("body", "")
            )
            results.append({
                "email_id": email.get("id"),
                "sentiment": sentiment,
                "score": score
            })
        
        return results
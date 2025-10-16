"""
Email processing service that orchestrates AI analysis pipeline
"""

from typing import List, Dict, Any, Optional
import asyncio
import logging
from datetime import datetime

from app.agents import CategorizationAgent, SentimentAgent, SummarizationAgent, ReplyAgent
from app.models.email import Email, EmailAnalysisResult, EmailCategory, SentimentType
from .encryption_service import EncryptionService

logger = logging.getLogger(__name__)


class ProcessingService:
    """Service for processing emails through AI pipeline"""
    
    def __init__(self, encryption_service: EncryptionService):
        self.encryption_service = encryption_service
        
        # Initialize AI agents
        self.categorization_agent = CategorizationAgent()
        self.sentiment_agent = SentimentAgent()
        self.summarization_agent = SummarizationAgent()
        self.reply_agent = ReplyAgent()
    
    async def process_email(self, email_data: Dict[str, Any], user_name: str = "User") -> EmailAnalysisResult:
        """
        Process a single email through the complete AI pipeline
        
        Args:
            email_data: Email data dictionary
            user_name: Name of the user for reply generation
            
        Returns:
            EmailAnalysisResult with all AI analysis
        """
        try:
            sender = email_data.get("sender", "")
            subject = email_data.get("subject", "")
            body = email_data.get("body", "")
            
            logger.info(f"Processing email from {sender}: {subject[:50]}...")
            
            # Run all AI agents in parallel for efficiency
            tasks = [
                self.categorization_agent.categorize_email(sender, subject, body),
                self.sentiment_agent.analyze_sentiment(sender, subject, body),
                self.summarization_agent.summarize_email(sender, subject, body),
                self.reply_agent.generate_reply(sender, subject, body, user_name)
            ]
            
            # Execute all tasks concurrently
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Parse results
            category, category_confidence = results[0] if not isinstance(results[0], Exception) else (EmailCategory.OTHER, 0.1)
            sentiment, sentiment_score = results[1] if not isinstance(results[1], Exception) else (SentimentType.NEUTRAL, 0.5)
            summary = results[2] if not isinstance(results[2], Exception) else "Email processing failed"
            reply_suggestion = results[3] if not isinstance(results[3], Exception) else "Unable to generate reply"
            
            # Calculate priority score
            priority_score = self._calculate_priority_score(
                category, category_confidence, sentiment, sentiment_score, subject, body
            )
            
            analysis_result = EmailAnalysisResult(
                category=category,
                category_confidence=category_confidence,
                sentiment=sentiment,
                sentiment_score=sentiment_score,
                summary=summary,
                reply_suggestion=reply_suggestion,
                priority_score=priority_score
            )
            
            logger.info(f"Email processed successfully: {category.value}, {sentiment.value}, priority={priority_score:.2f}")
            return analysis_result
            
        except Exception as e:
            logger.error(f"Error processing email: {str(e)}")
            # Return default analysis on error
            return EmailAnalysisResult(
                category=EmailCategory.OTHER,
                category_confidence=0.1,
                sentiment=SentimentType.NEUTRAL,
                sentiment_score=0.5,
                summary="Failed to process email",
                reply_suggestion="Thank you for your email. I'll review this and get back to you.",
                priority_score=0.5
            )
    
    async def batch_process_emails(
        self, 
        emails: List[Dict[str, Any]], 
        user_name: str = "User",
        max_concurrent: int = 5
    ) -> List[EmailAnalysisResult]:
        """
        Process multiple emails in batches with concurrency control
        
        Args:
            emails: List of email data dictionaries
            user_name: Name of the user for reply generation
            max_concurrent: Maximum number of emails to process concurrently
            
        Returns:
            List of EmailAnalysisResult objects
        """
        if not emails:
            return []
        
        logger.info(f"Starting batch processing of {len(emails)} emails")
        
        # Create semaphore to limit concurrency
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def process_with_semaphore(email_data):
            async with semaphore:
                return await self.process_email(email_data, user_name)
        
        # Process all emails with controlled concurrency
        tasks = [process_with_semaphore(email) for email in emails]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out exceptions and return valid results
        valid_results = [
            result for result in results 
            if not isinstance(result, Exception)
        ]
        
        logger.info(f"Batch processing completed: {len(valid_results)}/{len(emails)} successful")
        return valid_results
    
    def _calculate_priority_score(
        self, 
        category: EmailCategory, 
        category_confidence: float,
        sentiment: SentimentType, 
        sentiment_score: float,
        subject: str, 
        body: str
    ) -> float:
        """
        Calculate priority score for an email based on various factors
        
        Args:
            category: Email category
            category_confidence: Confidence in categorization
            sentiment: Email sentiment
            sentiment_score: Sentiment confidence score
            subject: Email subject
            body: Email body
            
        Returns:
            Priority score between 0.0 and 1.0
        """
        try:
            # Base priority by category
            category_weights = {
                EmailCategory.URGENT: 0.9,
                EmailCategory.WORK: 0.7,
                EmailCategory.FINANCE: 0.8,
                EmailCategory.PERSONAL: 0.5,
                EmailCategory.SOCIAL: 0.3,
                EmailCategory.NEWSLETTER: 0.2,
                EmailCategory.PROMOTION: 0.1,
                EmailCategory.SPAM: 0.0,
                EmailCategory.OTHER: 0.4
            }
            
            base_priority = category_weights.get(category, 0.4)
            
            # Adjust by category confidence
            base_priority *= category_confidence
            
            # Sentiment adjustments
            if sentiment == SentimentType.NEGATIVE:
                base_priority += 0.2  # Negative emails might need attention
            elif sentiment == SentimentType.POSITIVE:
                base_priority += 0.1  # Positive emails are important but less urgent
            
            # Keyword-based priority boosts
            urgent_keywords = [
                'urgent', 'asap', 'immediately', 'deadline', 'emergency',
                'critical', 'important', 'rush', 'priority', 'escalation'
            ]
            
            action_keywords = [
                'action required', 'please review', 'need response', 'waiting for',
                'follow up', 'reminder', 'overdue', 'pending'
            ]
            
            text_to_check = (subject + " " + body).lower()
            
            # Check for urgent keywords
            urgent_count = sum(1 for keyword in urgent_keywords if keyword in text_to_check)
            if urgent_count > 0:
                base_priority += min(0.3, urgent_count * 0.1)
            
            # Check for action keywords
            action_count = sum(1 for keyword in action_keywords if keyword in text_to_check)
            if action_count > 0:
                base_priority += min(0.2, action_count * 0.05)
            
            # Time-sensitive indicators
            time_indicators = ['today', 'tomorrow', 'this week', 'by end of day', 'eod']
            time_count = sum(1 for indicator in time_indicators if indicator in text_to_check)
            if time_count > 0:
                base_priority += min(0.2, time_count * 0.1)
            
            # Question marks indicate requests for response
            question_count = text_to_check.count('?')
            if question_count > 0:
                base_priority += min(0.1, question_count * 0.02)
            
            # Ensure score is within bounds
            priority_score = max(0.0, min(1.0, base_priority))
            
            return round(priority_score, 3)
            
        except Exception as e:
            logger.error(f"Error calculating priority score: {str(e)}")
            return 0.5  # Default middle priority
    
    async def generate_quick_replies(self, email_data: Dict[str, Any]) -> List[str]:
        """
        Generate quick reply options for an email
        
        Args:
            email_data: Email data dictionary
            
        Returns:
            List of quick reply options
        """
        try:
            sender = email_data.get("sender", "")
            subject = email_data.get("subject", "")
            body = email_data.get("body", "")
            
            return await self.reply_agent.generate_quick_replies(sender, subject, body)
            
        except Exception as e:
            logger.error(f"Error generating quick replies: {str(e)}")
            return [
                "Thank you for your email.",
                "I'll look into this and get back to you.",
                "Could you provide more information?"
            ]
    
    async def reprocess_email(
        self, 
        email_data: Dict[str, Any], 
        user_name: str = "User",
        agents_to_run: List[str] = None
    ) -> Dict[str, Any]:
        """
        Reprocess specific aspects of an email
        
        Args:
            email_data: Email data dictionary
            user_name: Name of the user for reply generation
            agents_to_run: List of agent names to run (default: all)
            
        Returns:
            Dictionary with updated analysis results
        """
        if agents_to_run is None:
            agents_to_run = ['categorization', 'sentiment', 'summarization', 'reply']
        
        sender = email_data.get("sender", "")
        subject = email_data.get("subject", "")
        body = email_data.get("body", "")
        
        results = {}
        
        try:
            if 'categorization' in agents_to_run:
                category, confidence = await self.categorization_agent.categorize_email(sender, subject, body)
                results['category'] = category
                results['category_confidence'] = confidence
            
            if 'sentiment' in agents_to_run:
                sentiment, score = await self.sentiment_agent.analyze_sentiment(sender, subject, body)
                results['sentiment'] = sentiment
                results['sentiment_score'] = score
            
            if 'summarization' in agents_to_run:
                summary = await self.summarization_agent.summarize_email(sender, subject, body)
                results['summary'] = summary
            
            if 'reply' in agents_to_run:
                reply = await self.reply_agent.generate_reply(sender, subject, body, user_name)
                results['reply_suggestion'] = reply
            
            # Recalculate priority if we have the necessary data
            if 'category' in results and 'sentiment' in results:
                priority_score = self._calculate_priority_score(
                    results['category'], results.get('category_confidence', 0.5),
                    results['sentiment'], results.get('sentiment_score', 0.5),
                    subject, body
                )
                results['priority_score'] = priority_score
            
            return results
            
        except Exception as e:
            logger.error(f"Error reprocessing email: {str(e)}")
            return {}
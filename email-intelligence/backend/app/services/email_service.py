"""
Email service for database operations and email management
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import logging
from databases import Database

from app.models.email import Email, EmailCreate, EmailUpdate, EmailResponse, EmailCategory, SentimentType
from .encryption_service import EncryptionService

logger = logging.getLogger(__name__)


class EmailService:
    """Service for email database operations"""
    
    def __init__(self, database: Database, encryption_service: EncryptionService):
        self.db = database
        self.encryption_service = encryption_service
    
    async def create_email(self, email_data: EmailCreate, user_id: str) -> str:
        """
        Create a new email record in database
        
        Args:
            email_data: Email creation data
            user_id: ID of the user who owns this email
            
        Returns:
            Created email ID
        """
        try:
            # Encrypt sensitive data
            encrypted_body = self.encryption_service.encrypt_email_body(email_data.body)
            encrypted_reply = ""
            if email_data.reply_suggestion:
                encrypted_reply = self.encryption_service.encrypt_text(email_data.reply_suggestion)
            
            query = """
                INSERT INTO emails (
                    user_id, sender, recipient, subject, body, thread_id, message_id,
                    received_at, category, category_confidence, sentiment, sentiment_score,
                    summary, reply_suggestion, priority_score, attachments, headers,
                    is_read, is_processed, created_at, updated_at
                ) VALUES (
                    :user_id, :sender, :recipient, :subject, :body, :thread_id, :message_id,
                    :received_at, :category, :category_confidence, :sentiment, :sentiment_score,
                    :summary, :reply_suggestion, :priority_score, :attachments, :headers,
                    :is_read, :is_processed, :created_at, :updated_at
                ) RETURNING id
            """
            
            now = datetime.utcnow()
            values = {
                "user_id": user_id,
                "sender": email_data.sender,
                "recipient": email_data.recipient,
                "subject": email_data.subject,
                "body": encrypted_body,
                "thread_id": email_data.thread_id,
                "message_id": email_data.message_id,
                "received_at": email_data.received_at,
                "category": email_data.category.value if email_data.category else None,
                "category_confidence": email_data.category_confidence,
                "sentiment": email_data.sentiment.value if email_data.sentiment else None,
                "sentiment_score": email_data.sentiment_score,
                "summary": email_data.summary,
                "reply_suggestion": encrypted_reply,
                "priority_score": email_data.priority_score,
                "attachments": email_data.attachments,
                "headers": email_data.headers,
                "is_read": email_data.is_read,
                "is_processed": email_data.is_processed,
                "created_at": now,
                "updated_at": now
            }
            
            result = await self.db.fetch_one(query, values)
            email_id = result["id"]
            
            logger.info(f"Created email record with ID: {email_id}")
            return email_id
            
        except Exception as e:
            logger.error(f"Error creating email: {str(e)}")
            raise
    
    async def get_email_by_id(self, email_id: str, user_id: str) -> Optional[Email]:
        """
        Get email by ID for a specific user
        
        Args:
            email_id: Email ID to retrieve
            user_id: User ID for authorization
            
        Returns:
            Email object or None if not found
        """
        try:
            query = """
                SELECT * FROM emails 
                WHERE id = :email_id AND user_id = :user_id
            """
            
            result = await self.db.fetch_one(query, {"email_id": email_id, "user_id": user_id})
            
            if not result:
                return None
            
            # Decrypt sensitive data
            email_dict = dict(result)
            email_dict["body"] = self.encryption_service.decrypt_email_body(email_dict["body"])
            if email_dict["reply_suggestion"]:
                email_dict["reply_suggestion"] = self.encryption_service.decrypt_text(email_dict["reply_suggestion"])
            
            # Convert string enums back to enum objects
            if email_dict["category"]:
                email_dict["category"] = EmailCategory(email_dict["category"])
            if email_dict["sentiment"]:
                email_dict["sentiment"] = SentimentType(email_dict["sentiment"])
            
            return Email(**email_dict)
            
        except Exception as e:
            logger.error(f"Error retrieving email {email_id}: {str(e)}")
            return None
    
    async def update_email(self, email_id: str, user_id: str, update_data: EmailUpdate) -> bool:
        """
        Update email record
        
        Args:
            email_id: Email ID to update
            user_id: User ID for authorization
            update_data: Update data
            
        Returns:
            True if updated successfully, False otherwise
        """
        try:
            # Build dynamic update query
            update_fields = []
            values = {"email_id": email_id, "user_id": user_id, "updated_at": datetime.utcnow()}
            
            for field, value in update_data.dict(exclude_unset=True).items():
                if field == "reply_suggestion" and value:
                    # Encrypt reply suggestion
                    values[field] = self.encryption_service.encrypt_text(value)
                elif field in ["category", "sentiment"] and value:
                    # Convert enum to string
                    values[field] = value.value
                else:
                    values[field] = value
                
                update_fields.append(f"{field} = :{field}")
            
            if not update_fields:
                return True  # Nothing to update
            
            update_fields.append("updated_at = :updated_at")
            
            query = f"""
                UPDATE emails 
                SET {', '.join(update_fields)}
                WHERE id = :email_id AND user_id = :user_id
            """
            
            result = await self.db.execute(query, values)
            
            logger.info(f"Updated email {email_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error updating email {email_id}: {str(e)}")
            return False
    
    async def get_emails_by_user(
        self, 
        user_id: str, 
        limit: int = 50, 
        offset: int = 0,
        category: Optional[EmailCategory] = None,
        sentiment: Optional[SentimentType] = None,
        is_read: Optional[bool] = None,
        min_priority: Optional[float] = None
    ) -> List[EmailResponse]:
        """
        Get emails for a user with filtering options
        
        Args:
            user_id: User ID
            limit: Maximum number of emails to return
            offset: Number of emails to skip
            category: Filter by category
            sentiment: Filter by sentiment
            is_read: Filter by read status
            min_priority: Minimum priority score
            
        Returns:
            List of EmailResponse objects
        """
        try:
            # Build dynamic WHERE clause
            where_conditions = ["user_id = :user_id"]
            values = {"user_id": user_id, "limit": limit, "offset": offset}
            
            if category:
                where_conditions.append("category = :category")
                values["category"] = category.value
            
            if sentiment:
                where_conditions.append("sentiment = :sentiment")
                values["sentiment"] = sentiment.value
            
            if is_read is not None:
                where_conditions.append("is_read = :is_read")
                values["is_read"] = is_read
            
            if min_priority is not None:
                where_conditions.append("priority_score >= :min_priority")
                values["min_priority"] = min_priority
            
            where_clause = " AND ".join(where_conditions)
            
            query = f"""
                SELECT id, sender, subject, category, sentiment, summary, 
                       priority_score, received_at, is_read
                FROM emails 
                WHERE {where_clause}
                ORDER BY received_at DESC
                LIMIT :limit OFFSET :offset
            """
            
            results = await self.db.fetch_all(query, values)
            
            emails = []
            for result in results:
                email_dict = dict(result)
                
                # Convert string enums back to enum objects
                if email_dict["category"]:
                    email_dict["category"] = EmailCategory(email_dict["category"])
                if email_dict["sentiment"]:
                    email_dict["sentiment"] = SentimentType(email_dict["sentiment"])
                
                emails.append(EmailResponse(**email_dict))
            
            return emails
            
        except Exception as e:
            logger.error(f"Error retrieving emails for user {user_id}: {str(e)}")
            return []
    
    async def get_unprocessed_emails(self, user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Get unprocessed emails for a user
        
        Args:
            user_id: User ID
            limit: Maximum number of emails to return
            
        Returns:
            List of unprocessed email dictionaries
        """
        try:
            query = """
                SELECT * FROM emails 
                WHERE user_id = :user_id AND is_processed = false
                ORDER BY received_at ASC
                LIMIT :limit
            """
            
            results = await self.db.fetch_all(query, {"user_id": user_id, "limit": limit})
            
            emails = []
            for result in results:
                email_dict = dict(result)
                # Decrypt body for processing
                email_dict["body"] = self.encryption_service.decrypt_email_body(email_dict["body"])
                emails.append(email_dict)
            
            return emails
            
        except Exception as e:
            logger.error(f"Error retrieving unprocessed emails: {str(e)}")
            return []
    
    async def mark_emails_as_processed(self, email_ids: List[str], user_id: str) -> bool:
        """
        Mark emails as processed
        
        Args:
            email_ids: List of email IDs to mark as processed
            user_id: User ID for authorization
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if not email_ids:
                return True
            
            placeholders = ",".join([f":id_{i}" for i in range(len(email_ids))])
            values = {"user_id": user_id, "updated_at": datetime.utcnow()}
            
            for i, email_id in enumerate(email_ids):
                values[f"id_{i}"] = email_id
            
            query = f"""
                UPDATE emails 
                SET is_processed = true, updated_at = :updated_at
                WHERE id IN ({placeholders}) AND user_id = :user_id
            """
            
            await self.db.execute(query, values)
            
            logger.info(f"Marked {len(email_ids)} emails as processed")
            return True
            
        except Exception as e:
            logger.error(f"Error marking emails as processed: {str(e)}")
            return False
    
    async def get_email_statistics(self, user_id: str, days: int = 7) -> Dict[str, Any]:
        """
        Get email statistics for a user
        
        Args:
            user_id: User ID
            days: Number of days to look back
            
        Returns:
            Dictionary with email statistics
        """
        try:
            since_date = datetime.utcnow() - timedelta(days=days)
            
            # Total emails
            total_query = """
                SELECT COUNT(*) as total FROM emails 
                WHERE user_id = :user_id AND received_at >= :since_date
            """
            total_result = await self.db.fetch_one(total_query, {"user_id": user_id, "since_date": since_date})
            
            # Category breakdown
            category_query = """
                SELECT category, COUNT(*) as count FROM emails 
                WHERE user_id = :user_id AND received_at >= :since_date AND category IS NOT NULL
                GROUP BY category
            """
            category_results = await self.db.fetch_all(category_query, {"user_id": user_id, "since_date": since_date})
            
            # Sentiment breakdown
            sentiment_query = """
                SELECT sentiment, COUNT(*) as count FROM emails 
                WHERE user_id = :user_id AND received_at >= :since_date AND sentiment IS NOT NULL
                GROUP BY sentiment
            """
            sentiment_results = await self.db.fetch_all(sentiment_query, {"user_id": user_id, "since_date": since_date})
            
            # Unread count
            unread_query = """
                SELECT COUNT(*) as unread FROM emails 
                WHERE user_id = :user_id AND is_read = false
            """
            unread_result = await self.db.fetch_one(unread_query, {"user_id": user_id})
            
            # High priority count
            priority_query = """
                SELECT COUNT(*) as high_priority FROM emails 
                WHERE user_id = :user_id AND priority_score >= 0.7 AND received_at >= :since_date
            """
            priority_result = await self.db.fetch_one(priority_query, {"user_id": user_id, "since_date": since_date})
            
            return {
                "total_emails": total_result["total"],
                "unread_emails": unread_result["unread"],
                "high_priority_emails": priority_result["high_priority"],
                "category_breakdown": {row["category"]: row["count"] for row in category_results},
                "sentiment_breakdown": {row["sentiment"]: row["count"] for row in sentiment_results},
                "period_days": days
            }
            
        except Exception as e:
            logger.error(f"Error getting email statistics: {str(e)}")
            return {
                "total_emails": 0,
                "unread_emails": 0,
                "high_priority_emails": 0,
                "category_breakdown": {},
                "sentiment_breakdown": {},
                "period_days": days
            }
    
    async def delete_old_emails(self, user_id: str, days_old: int = 90) -> int:
        """
        Delete emails older than specified days (for data retention)
        
        Args:
            user_id: User ID
            days_old: Delete emails older than this many days
            
        Returns:
            Number of emails deleted
        """
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_old)
            
            query = """
                DELETE FROM emails 
                WHERE user_id = :user_id AND received_at < :cutoff_date
            """
            
            result = await self.db.execute(query, {"user_id": user_id, "cutoff_date": cutoff_date})
            
            logger.info(f"Deleted {result} old emails for user {user_id}")
            return result
            
        except Exception as e:
            logger.error(f"Error deleting old emails: {str(e)}")
            return 0
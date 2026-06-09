"""
Daily digest service for generating email summaries and insights
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, date, timedelta
import logging
from databases import Database

from app.models.daily_digest import DailyDigest, DailyDigestCreate, DigestInsights
from app.models.email import EmailCategory, SentimentType
from .email_service import EmailService

logger = logging.getLogger(__name__)


class DigestService:
    """Service for generating and managing daily email digests"""
    
    def __init__(self, database: Database, email_service: EmailService):
        self.db = database
        self.email_service = email_service
    
    async def generate_daily_digest(self, user_id: str, digest_date: date = None) -> Optional[DailyDigest]:
        """
        Generate daily digest for a user
        
        Args:
            user_id: User ID to generate digest for
            digest_date: Date to generate digest for (default: today)
            
        Returns:
            DailyDigest object or None if no emails found
        """
        if digest_date is None:
            digest_date = date.today()
        
        try:
            logger.info(f"Generating daily digest for user {user_id} on {digest_date}")
            
            # Get emails for the day
            start_datetime = datetime.combine(digest_date, datetime.min.time())
            end_datetime = datetime.combine(digest_date, datetime.max.time())
            
            emails_query = """
                SELECT * FROM emails 
                WHERE user_id = :user_id 
                AND received_at >= :start_date 
                AND received_at <= :end_date
                ORDER BY received_at DESC
            """
            
            emails = await self.db.fetch_all(emails_query, {
                "user_id": user_id,
                "start_date": start_datetime,
                "end_date": end_datetime
            })
            
            if not emails:
                logger.info(f"No emails found for user {user_id} on {digest_date}")
                return None
            
            # Generate insights and summary
            insights = await self._generate_insights(emails, user_id, digest_date)
            summary = await self._generate_summary(emails, insights)
            
            # Create digest record
            digest_data = DailyDigestCreate(
                user_id=user_id,
                digest_date=digest_date,
                summary=summary,
                insights=insights,
                email_count=len(emails),
                urgent_count=insights["urgent_emails"],
                category_breakdown=insights["category_breakdown"],
                sentiment_breakdown=insights["sentiment_breakdown"],
                top_senders=insights["top_senders"],
                priority_emails=insights["priority_emails"]
            )
            
            # Save to database
            digest_id = await self._save_digest(digest_data)
            
            # Return complete digest object
            digest = DailyDigest(
                id=digest_id,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
                **digest_data.dict()
            )
            
            logger.info(f"Generated daily digest {digest_id} with {len(emails)} emails")
            return digest
            
        except Exception as e:
            logger.error(f"Error generating daily digest: {str(e)}")
            return None
    
    async def _generate_insights(self, emails: List[Dict], user_id: str, digest_date: date) -> Dict[str, Any]:
        """Generate insights from email data"""
        
        # Basic counts
        total_emails = len(emails)
        urgent_emails = sum(1 for email in emails if email.get("priority_score", 0) >= 0.7)
        unread_emails = sum(1 for email in emails if not email.get("is_read", False))
        
        # Category breakdown
        category_counts = {}
        for email in emails:
            category = email.get("category")
            if category:
                category_counts[category] = category_counts.get(category, 0) + 1
        
        # Sentiment breakdown
        sentiment_counts = {}
        sentiment_scores = []
        for email in emails:
            sentiment = email.get("sentiment")
            if sentiment:
                sentiment_counts[sentiment] = sentiment_counts.get(sentiment, 0) + 1
            
            score = email.get("sentiment_score")
            if score is not None:
                sentiment_scores.append(score)
        
        avg_sentiment_score = sum(sentiment_scores) / len(sentiment_scores) if sentiment_scores else 0.5
        
        # Top senders
        sender_counts = {}
        for email in emails:
            sender = email.get("sender", "")
            if sender:
                sender_counts[sender] = sender_counts.get(sender, 0) + 1
        
        top_senders = [
            {"sender": sender, "count": count}
            for sender, count in sorted(sender_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        ]
        
        # Busiest hour analysis
        hour_counts = {}
        for email in emails:
            received_at = email.get("received_at")
            if received_at:
                if isinstance(received_at, str):
                    received_at = datetime.fromisoformat(received_at.replace('Z', '+00:00'))
                hour = received_at.hour
                hour_counts[hour] = hour_counts.get(hour, 0) + 1
        
        busiest_hour = max(hour_counts.items(), key=lambda x: x[1])[0] if hour_counts else 9
        
        # Priority emails (high priority email IDs)
        priority_emails = [
            email["id"] for email in emails 
            if email.get("priority_score", 0) >= 0.7
        ][:10]  # Limit to top 10
        
        # Response needed count (emails with questions or action items)
        response_needed = sum(
            1 for email in emails 
            if email.get("body", "").count("?") > 0 or 
               any(keyword in email.get("body", "").lower() 
                   for keyword in ["please", "need", "required", "action"])
        )
        
        # Category trends (compare with yesterday)
        yesterday = digest_date - timedelta(days=1)
        yesterday_stats = await self.email_service.get_email_statistics(user_id, days=1)
        
        category_trends = {}
        for category, count in category_counts.items():
            yesterday_count = yesterday_stats.get("category_breakdown", {}).get(category, 0)
            if yesterday_count > 0:
                trend = ((count - yesterday_count) / yesterday_count) * 100
                category_trends[category] = round(trend, 1)
            else:
                category_trends[category] = 100.0 if count > 0 else 0.0
        
        return {
            "total_emails": total_emails,
            "urgent_emails": urgent_emails,
            "unread_emails": unread_emails,
            "avg_sentiment_score": round(avg_sentiment_score, 2),
            "most_active_sender": top_senders[0]["sender"] if top_senders else "None",
            "busiest_hour": busiest_hour,
            "response_needed_count": response_needed,
            "category_breakdown": category_counts,
            "sentiment_breakdown": sentiment_counts,
            "top_senders": top_senders,
            "priority_emails": priority_emails,
            "category_trends": category_trends
        }
    
    async def _generate_summary(self, emails: List[Dict], insights: Dict[str, Any]) -> str:
        """Generate human-readable summary text"""
        
        total = insights["total_emails"]
        urgent = insights["urgent_emails"]
        unread = insights["unread_emails"]
        top_sender = insights["most_active_sender"]
        busiest_hour = insights["busiest_hour"]
        response_needed = insights["response_needed_count"]
        
        # Build summary text
        summary_parts = []
        
        # Opening
        if total == 0:
            return "No emails received today."
        elif total == 1:
            summary_parts.append("You received 1 email today.")
        else:
            summary_parts.append(f"You received {total} emails today.")
        
        # Urgent emails
        if urgent > 0:
            if urgent == 1:
                summary_parts.append("1 email requires urgent attention.")
            else:
                summary_parts.append(f"{urgent} emails require urgent attention.")
        
        # Unread emails
        if unread > 0:
            if unread == 1:
                summary_parts.append("1 email remains unread.")
            else:
                summary_parts.append(f"{unread} emails remain unread.")
        
        # Top sender
        if top_sender and top_sender != "None":
            sender_count = insights["top_senders"][0]["count"]
            if sender_count > 1:
                summary_parts.append(f"Most emails came from {top_sender} ({sender_count} emails).")
        
        # Activity pattern
        if busiest_hour is not None:
            if busiest_hour < 12:
                time_str = f"{busiest_hour}:00 AM"
            elif busiest_hour == 12:
                time_str = "12:00 PM"
            else:
                time_str = f"{busiest_hour-12}:00 PM"
            summary_parts.append(f"Peak email activity was around {time_str}.")
        
        # Response needed
        if response_needed > 0:
            if response_needed == 1:
                summary_parts.append("1 email appears to need a response.")
            else:
                summary_parts.append(f"{response_needed} emails appear to need responses.")
        
        # Category highlights
        categories = insights["category_breakdown"]
        if categories:
            top_category = max(categories.items(), key=lambda x: x[1])
            if top_category[1] > 1:
                category_name = top_category[0].replace("_", " ").title()
                summary_parts.append(f"Most emails were categorized as {category_name} ({top_category[1]} emails).")
        
        # Sentiment overview
        sentiments = insights["sentiment_breakdown"]
        if sentiments:
            positive_count = sentiments.get("positive", 0)
            negative_count = sentiments.get("negative", 0)
            
            if negative_count > 0:
                summary_parts.append(f"{negative_count} emails had negative sentiment - these may need attention.")
            elif positive_count > total * 0.7:
                summary_parts.append("Most emails had positive sentiment.")
        
        return " ".join(summary_parts)
    
    async def _save_digest(self, digest_data: DailyDigestCreate) -> str:
        """Save digest to database"""
        
        # Check if digest already exists for this date
        existing_query = """
            SELECT id FROM daily_digests 
            WHERE user_id = :user_id AND digest_date = :digest_date
        """
        existing = await self.db.fetch_one(existing_query, {
            "user_id": digest_data.user_id,
            "digest_date": digest_data.digest_date
        })
        
        if existing:
            # Update existing digest
            update_query = """
                UPDATE daily_digests 
                SET summary = :summary, insights = :insights, email_count = :email_count,
                    urgent_count = :urgent_count, category_breakdown = :category_breakdown,
                    sentiment_breakdown = :sentiment_breakdown, top_senders = :top_senders,
                    priority_emails = :priority_emails, updated_at = :updated_at
                WHERE id = :id
            """
            
            await self.db.execute(update_query, {
                "id": existing["id"],
                "summary": digest_data.summary,
                "insights": digest_data.insights,
                "email_count": digest_data.email_count,
                "urgent_count": digest_data.urgent_count,
                "category_breakdown": digest_data.category_breakdown,
                "sentiment_breakdown": digest_data.sentiment_breakdown,
                "top_senders": digest_data.top_senders,
                "priority_emails": digest_data.priority_emails,
                "updated_at": datetime.utcnow()
            })
            
            return existing["id"]
        
        else:
            # Create new digest
            insert_query = """
                INSERT INTO daily_digests (
                    user_id, digest_date, summary, insights, email_count,
                    urgent_count, category_breakdown, sentiment_breakdown,
                    top_senders, priority_emails, created_at, updated_at
                ) VALUES (
                    :user_id, :digest_date, :summary, :insights, :email_count,
                    :urgent_count, :category_breakdown, :sentiment_breakdown,
                    :top_senders, :priority_emails, :created_at, :updated_at
                ) RETURNING id
            """
            
            now = datetime.utcnow()
            result = await self.db.fetch_one(insert_query, {
                "user_id": digest_data.user_id,
                "digest_date": digest_data.digest_date,
                "summary": digest_data.summary,
                "insights": digest_data.insights,
                "email_count": digest_data.email_count,
                "urgent_count": digest_data.urgent_count,
                "category_breakdown": digest_data.category_breakdown,
                "sentiment_breakdown": digest_data.sentiment_breakdown,
                "top_senders": digest_data.top_senders,
                "priority_emails": digest_data.priority_emails,
                "created_at": now,
                "updated_at": now
            })
            
            return result["id"]
    
    async def get_digest_by_date(self, user_id: str, digest_date: date) -> Optional[DailyDigest]:
        """Get digest for a specific date"""
        
        try:
            query = """
                SELECT * FROM daily_digests 
                WHERE user_id = :user_id AND digest_date = :digest_date
            """
            
            result = await self.db.fetch_one(query, {
                "user_id": user_id,
                "digest_date": digest_date
            })
            
            if result:
                return DailyDigest(**dict(result))
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving digest: {str(e)}")
            return None
    
    async def get_recent_digests(self, user_id: str, days: int = 7) -> List[DailyDigest]:
        """Get recent digests for a user"""
        
        try:
            since_date = date.today() - timedelta(days=days)
            
            query = """
                SELECT * FROM daily_digests 
                WHERE user_id = :user_id AND digest_date >= :since_date
                ORDER BY digest_date DESC
            """
            
            results = await self.db.fetch_all(query, {
                "user_id": user_id,
                "since_date": since_date
            })
            
            return [DailyDigest(**dict(result)) for result in results]
            
        except Exception as e:
            logger.error(f"Error retrieving recent digests: {str(e)}")
            return []
    
    async def generate_weekly_summary(self, user_id: str, week_start: date = None) -> Dict[str, Any]:
        """Generate weekly summary from daily digests"""
        
        if week_start is None:
            # Start of current week (Monday)
            today = date.today()
            week_start = today - timedelta(days=today.weekday())
        
        week_end = week_start + timedelta(days=6)
        
        try:
            query = """
                SELECT * FROM daily_digests 
                WHERE user_id = :user_id 
                AND digest_date >= :week_start 
                AND digest_date <= :week_end
                ORDER BY digest_date
            """
            
            digests = await self.db.fetch_all(query, {
                "user_id": user_id,
                "week_start": week_start,
                "week_end": week_end
            })
            
            if not digests:
                return {
                    "week_start": week_start,
                    "week_end": week_end,
                    "total_emails": 0,
                    "daily_breakdown": {},
                    "summary": "No email activity this week."
                }
            
            # Aggregate weekly data
            total_emails = sum(digest["email_count"] for digest in digests)
            total_urgent = sum(digest["urgent_count"] for digest in digests)
            
            # Daily breakdown
            daily_breakdown = {
                str(digest["digest_date"]): {
                    "emails": digest["email_count"],
                    "urgent": digest["urgent_count"]
                }
                for digest in digests
            }
            
            # Weekly summary
            avg_daily = total_emails / 7
            summary = f"This week you received {total_emails} emails ({avg_daily:.1f} per day on average)."
            
            if total_urgent > 0:
                summary += f" {total_urgent} emails required urgent attention."
            
            return {
                "week_start": week_start,
                "week_end": week_end,
                "total_emails": total_emails,
                "total_urgent": total_urgent,
                "avg_daily_emails": round(avg_daily, 1),
                "daily_breakdown": daily_breakdown,
                "summary": summary
            }
            
        except Exception as e:
            logger.error(f"Error generating weekly summary: {str(e)}")
            return {
                "week_start": week_start,
                "week_end": week_end,
                "total_emails": 0,
                "summary": "Error generating weekly summary."
            }
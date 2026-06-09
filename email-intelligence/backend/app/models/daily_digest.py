"""
Daily digest model definitions
"""

from pydantic import BaseModel
from typing import Dict, Any, List
from datetime import date, datetime


class DailyDigestBase(BaseModel):
    user_id: str
    digest_date: date
    summary: str
    insights: Dict[str, Any]  # Aggregated statistics and insights
    email_count: int
    urgent_count: int
    category_breakdown: Dict[str, int]
    sentiment_breakdown: Dict[str, int]
    top_senders: List[Dict[str, Any]]
    priority_emails: List[str]  # List of email IDs


class DailyDigestCreate(DailyDigestBase):
    pass


class DailyDigest(DailyDigestBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DigestInsights(BaseModel):
    total_emails: int
    urgent_emails: int
    avg_sentiment_score: float
    most_active_sender: str
    busiest_hour: int
    response_needed_count: int
    category_trends: Dict[str, float]  # Category name -> percentage change from yesterday
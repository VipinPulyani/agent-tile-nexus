"""
Email model definitions
"""

from pydantic import BaseModel, EmailStr
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class EmailCategory(str, Enum):
    WORK = "work"
    PERSONAL = "personal"
    URGENT = "urgent"
    PROMOTION = "promotion"
    SPAM = "spam"
    NEWSLETTER = "newsletter"
    FINANCE = "finance"
    SOCIAL = "social"
    OTHER = "other"


class SentimentType(str, Enum):
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"


class EmailBase(BaseModel):
    user_id: str
    sender: EmailStr
    recipient: EmailStr
    subject: str
    body: str  # Will be encrypted in storage
    thread_id: Optional[str] = None
    message_id: str
    received_at: datetime
    
    # AI Analysis fields
    category: Optional[EmailCategory] = None
    category_confidence: Optional[float] = None
    sentiment: Optional[SentimentType] = None
    sentiment_score: Optional[float] = None
    summary: Optional[str] = None
    reply_suggestion: Optional[str] = None
    priority_score: Optional[float] = None
    
    # Metadata
    attachments: List[Dict[str, Any]] = []
    headers: Dict[str, str] = {}
    is_read: bool = False
    is_processed: bool = False


class EmailCreate(EmailBase):
    pass


class EmailUpdate(BaseModel):
    category: Optional[EmailCategory] = None
    category_confidence: Optional[float] = None
    sentiment: Optional[SentimentType] = None
    sentiment_score: Optional[float] = None
    summary: Optional[str] = None
    reply_suggestion: Optional[str] = None
    priority_score: Optional[float] = None
    is_read: Optional[bool] = None
    is_processed: Optional[bool] = None


class Email(EmailBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class EmailResponse(BaseModel):
    id: str
    sender: EmailStr
    subject: str
    category: Optional[EmailCategory] = None
    sentiment: Optional[SentimentType] = None
    summary: Optional[str] = None
    priority_score: Optional[float] = None
    received_at: datetime
    is_read: bool


class EmailAnalysisResult(BaseModel):
    category: EmailCategory
    category_confidence: float
    sentiment: SentimentType
    sentiment_score: float
    summary: str
    reply_suggestion: str
    priority_score: float
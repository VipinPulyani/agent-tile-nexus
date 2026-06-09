"""
Database models for AI Email Intelligence System
"""

from .user import User, UserCreate, UserInDB
from .email import Email, EmailCreate, EmailUpdate
from .filter import Filter, FilterCreate, FilterUpdate
from .daily_digest import DailyDigest, DailyDigestCreate

__all__ = [
    "User",
    "UserCreate", 
    "UserInDB",
    "Email",
    "EmailCreate",
    "EmailUpdate", 
    "Filter",
    "FilterCreate",
    "FilterUpdate",
    "DailyDigest",
    "DailyDigestCreate"
]
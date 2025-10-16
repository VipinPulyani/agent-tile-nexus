"""
Filter model definitions for AI-based email filtering
"""

from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime


class FilterBase(BaseModel):
    user_id: str
    name: str
    rule_text: str  # Natural language filter rule
    compiled_rule: Dict[str, Any]  # Internal condition representation
    is_active: bool = True
    priority: int = 0  # Higher number = higher priority


class FilterCreate(FilterBase):
    pass


class FilterUpdate(BaseModel):
    name: Optional[str] = None
    rule_text: Optional[str] = None
    compiled_rule: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None
    priority: Optional[int] = None


class Filter(FilterBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class FilterMatch(BaseModel):
    filter_id: str
    email_id: str
    confidence: float
    matched_conditions: Dict[str, Any]
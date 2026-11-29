"""
Pydantic schemas for Content Items & Research Topics.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, Field, ConfigDict


class TopicCreate(BaseModel):
    title: str
    competition: Optional[str] = "General Football"
    category: Optional[str] = "Tactics / Analysis"
    trend_score: Optional[float] = 7.5
    summary: Optional[str] = None
    sources: Optional[List[Union[str, Dict[str, Any]]]] = Field(default_factory=list)


class TopicResponse(TopicCreate):
    id: int
    is_used: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ContentItemCreate(BaseModel):
    title: str
    hook: Optional[str] = None
    script_body: Optional[str] = None
    call_to_action: Optional[str] = None
    target_platform: Optional[str] = "youtube_shorts"
    duration_estimate_sec: Optional[int] = 45


class ContentItemResponse(ContentItemCreate):
    id: int
    status: str
    monetization_cleared: int
    copyright_risk_score: float
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

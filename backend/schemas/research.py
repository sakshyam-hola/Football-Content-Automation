"""
FootyFlow AI - Pydantic Schemas for Football Research (Phase 3)
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class CategoryConfigResponse(BaseModel):
    category_id: str
    name: str
    description: Optional[str] = None
    is_enabled: int
    priority_weight: float

    model_config = ConfigDict(from_attributes=True)


class CategoryToggleRequest(BaseModel):
    is_enabled: bool
    priority_weight: Optional[float] = 1.0


class ResearchSourceResponse(BaseModel):
    id: int
    name: str
    url: str
    source_type: str
    category_focus: str
    reliability_tier: str
    description: Optional[str] = None
    is_active: int
    last_fetched_at: Optional[datetime] = None
    last_status: str
    last_error: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ResearchSourceCreate(BaseModel):
    name: str
    url: str
    source_type: Optional[str] = "rss"
    category_focus: Optional[str] = "General Football"
    reliability_tier: Optional[str] = "tier_1_reputable"
    description: Optional[str] = None


class ResearchSourceToggle(BaseModel):
    is_active: bool


class ClaimEvidenceSchema(BaseModel):
    claim: str
    evidence_quote: Optional[str] = None
    source_name: str
    source_url: str
    is_verified: bool = False


class VideoAngleSchema(BaseModel):
    angle_title: str
    hook_concept: str
    target_platform: Optional[str] = "YouTube Shorts / TikTok"
    retention_strategy: Optional[str] = "Curiosity Loop"


class ResearchTopicResponse(BaseModel):
    id: int
    title: str
    competition: str
    category: str
    category_id: str
    primary_entity: Optional[str] = None
    entities: List[str] = Field(default_factory=list)
    summary: Optional[str] = None
    content_hash: Optional[str] = None
    publication_date: Optional[datetime] = None
    trend_score: float
    score_breakdown: Dict[str, Any] = Field(default_factory=dict)
    is_rumour: int
    verification_status: str
    claim_evidence: List[Dict[str, Any]] = Field(default_factory=list)
    video_angles: List[Dict[str, Any]] = Field(default_factory=list)
    policy_flags: List[Dict[str, Any]] = Field(default_factory=list)
    sources: List[Dict[str, Any]] = Field(default_factory=list)
    approval_status: str
    approval_notes: Optional[str] = None
    is_used: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TopicApprovalRequest(BaseModel):
    approval_status: str = "approved" # approved, rejected, pending
    approval_notes: Optional[str] = None


class TopicDiscoverRequest(BaseModel):
    category_ids: Optional[List[str]] = None
    max_topics: int = 10
    force_refresh: bool = False


class TopicDiscoverResponse(BaseModel):
    total_sources_checked: int
    articles_collected: int
    topics_discovered: int
    duplicates_skipped: int
    topics: List[ResearchTopicResponse] = Field(default_factory=list)


class RegenerateAnglesResponse(BaseModel):
    topic_id: int
    video_angles: List[Dict[str, Any]]

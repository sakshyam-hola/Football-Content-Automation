"""
FootyFlow AI - Pydantic Schemas for Policy Intelligence
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class PolicySourceResponse(BaseModel):
    id: int
    platform: str
    category: str
    name: str
    url: str
    description: Optional[str] = None
    is_active: int
    last_crawled_at: Optional[datetime] = None
    last_status: str
    last_error: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PolicySnapshotResponse(BaseModel):
    id: int
    source_id: int
    platform: str
    retrieved_at: datetime
    content_hash: str
    title: Optional[str] = None
    cleaned_text: str
    status: str
    error_message: Optional[str] = None
    char_count: int
    word_count: int

    model_config = ConfigDict(from_attributes=True)


class PolicyChangeResponse(BaseModel):
    id: int
    source_id: int
    previous_snapshot_id: Optional[int] = None
    current_snapshot_id: Optional[int] = None
    diff_summary: str
    added_sections: List[str] = Field(default_factory=list)
    removed_sections: List[str] = Field(default_factory=list)
    modified_sections: List[Dict[str, Any]] = Field(default_factory=list)
    importance_level: str
    is_reviewed: int
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    verification_status: str
    notes: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PolicyChangeReviewRequest(BaseModel):
    is_reviewed: bool = True
    reviewed_by: Optional[str] = "Admin / Reviewer"
    verification_status: Optional[str] = "verified" # verified, flagged_for_manual_review, pending
    notes: Optional[str] = None


class PolicyRuleResponse(BaseModel):
    id: int
    snapshot_id: Optional[int] = None
    source_id: int
    platform: str
    category: str
    rule_description: str
    avoid_guidance: str
    do_guidance: str
    source_url: str
    last_verified_date: datetime
    confidence_level: float
    human_verification_status: str
    extracted_by: str
    is_active: int

    model_config = ConfigDict(from_attributes=True)


class PolicyRuleVerifyRequest(BaseModel):
    human_verification_status: str = "verified" # verified, rejected, unreviewed


class PolicyCollectRequest(BaseModel):
    platform: Optional[str] = None
    source_id: Optional[int] = None
    run_interpretation: bool = True


class PolicyCollectResponse(BaseModel):
    total_sources: int
    sources_crawled: int
    new_snapshots: int
    unchanged_snapshots: int
    errors: int
    changes_detected: int
    rules_generated: int
    details: List[Dict[str, Any]] = Field(default_factory=list)


class PolicyStatusResponse(BaseModel):
    last_successful_collection: Optional[datetime] = None
    is_outdated: bool = False
    warning: Optional[str] = None
    total_sources: int
    total_snapshots: int
    total_rules: int
    unreviewed_changes: int
    platform_breakdown: Dict[str, Any] = Field(default_factory=dict)

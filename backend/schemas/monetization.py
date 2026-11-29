"""
Pydantic schemas for the Monetization Guardian (Phase 7).
"""

from datetime import datetime
from typing import List, Optional, Dict, Any

from pydantic import BaseModel, Field, ConfigDict, model_validator

from backend.models.monetization import (
    ExecutionStatus,
    ReviewStatus,
    FindingSeverity,
    OverallRiskStatus,
)

# ---------------------------------------------------------
# Assessment Schemas
# ---------------------------------------------------------

class AssessmentCreate(BaseModel):
    """Request to start a new monetization assessment for a video project."""

    video_project_id: int

    model_config = ConfigDict(use_enum_values=True)


class AssessmentSummary(BaseModel):
    id: int
    video_project_id: int
    execution_status: ExecutionStatus
    overall_risk: OverallRiskStatus
    risk_score: int = 0
    review_status: ReviewStatus
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)


class AssessmentStatusResponse(BaseModel):
    id: int
    video_project_id: int
    execution_status: ExecutionStatus
    overall_risk: OverallRiskStatus
    risk_score: int
    review_status: ReviewStatus
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)


class AssessmentDetail(AssessmentSummary):
    platform_assessments: List["PlatformAssessmentDetail"] = Field(default_factory=list)
    reviews: List["ReviewHistoryItem"] = Field(default_factory=list)
    interruption_finding: Optional["InterruptionFindingDetail"] = None

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)


# ---------------------------------------------------------
# Platform Assessment Schemas
# ---------------------------------------------------------

class PlatformAssessmentCreate(BaseModel):
    platform: str  # Could be an enum in the future

    model_config = ConfigDict(use_enum_values=True)


class PlatformAssessmentDetail(BaseModel):
    id: int
    assessment_id: int
    platform: str
    execution_status: ExecutionStatus
    findings: List["FindingDetail"] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)


# ---------------------------------------------------------
# Finding Schemas
# ---------------------------------------------------------

class FindingDetail(BaseModel):
    id: int
    platform_assessment_id: int
    severity: FindingSeverity
    description: str
    visual_asset_id: Optional[int] = None
    audio_asset_id: Optional[int] = None
    script_id: Optional[int] = None
    policy_source_id: Optional[int] = None
    location: Optional[str] = None
    resolved: bool = False
    resolved_at: Optional[datetime] = None
    resolution_notes: Optional[str] = None

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)


class FindingResolutionPayload(BaseModel):
    resolved: bool = True
    resolution_notes: Optional[str] = None

    model_config = ConfigDict(use_enum_values=True)


class GroupedFindingsResponse(BaseModel):
    assessment_id: int
    total_findings: int
    platforms: Dict[str, List[FindingDetail]] = Field(default_factory=dict)

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)


# ---------------------------------------------------------
# Review Schemas
# ---------------------------------------------------------

class ReviewSubmission(BaseModel):
    reviewer: str
    status: ReviewStatus
    notes: Optional[str] = None

    model_config = ConfigDict(use_enum_values=True)


class ReviewHistoryItem(BaseModel):
    id: int
    assessment_id: int
    reviewer: str
    status: ReviewStatus
    notes: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)


# ---------------------------------------------------------
# Interruption Finding Schemas
# ---------------------------------------------------------

class InterruptionFindingDetail(BaseModel):
    id: int
    assessment_id: int
    reason: str
    details: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------
# System Status Schema
# ---------------------------------------------------------

class MonetizationSystemStatus(BaseModel):
    active_jobs: int
    queue_length: int
    worker_capacity: int
    last_run: Optional[datetime] = None

    model_config = ConfigDict(use_enum_values=True)

# Forward references resolution
AssessmentDetail.model_rebuild()
PlatformAssessmentDetail.model_rebuild()
FindingDetail.model_rebuild()
ReviewHistoryItem.model_rebuild()
InterruptionFindingDetail.model_rebuild()
GroupedFindingsResponse.model_rebuild()

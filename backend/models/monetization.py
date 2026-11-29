"""
Monetization Guardian models (Phase 7).
"""

from datetime import datetime
from enum import Enum
from typing import List, Optional

from sqlalchemy import Column, Integer, String, Text, DateTime, Enum as SAEnum, ForeignKey, JSON, Boolean
from sqlalchemy.orm import relationship

from backend.database import Base
from backend.models.base import TimestampMixin
from backend.models.video import VideoProject
from backend.models.video import VisualAsset
from backend.models.audio import AudioAsset
from backend.models.script import Script
from backend.models.policy import PolicySource
from backend.models.content import PlatformType


class ExecutionStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    INCOMPLETE = "incomplete"

class ReviewStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    OVERRIDDEN = "overridden"

class FindingSeverity(str, Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class OverallRiskStatus(str, Enum):
    # Approved Stage 2 & 3 risk categories
    LOW_RISK = "low_risk"
    NEEDS_REVIEW = "needs_review"
    HIGH_RISK = "high_risk"
    BLOCKED = "blocked"
    INCOMPLETE = "incomplete"

    # Backward compatibility aliases
    CLEAR = "clear"
    FLAGGED = "flagged"
    UNKNOWN = "unknown"


def map_risk_category_to_status(category: str) -> OverallRiskStatus:
    """Maps a risk scoring engine category string to OverallRiskStatus."""
    cat = str(category).lower().strip()
    mapping = {
        "low_risk": OverallRiskStatus.LOW_RISK,
        "needs_review": OverallRiskStatus.NEEDS_REVIEW,
        "high_risk": OverallRiskStatus.HIGH_RISK,
        "blocked": OverallRiskStatus.BLOCKED,
        "incomplete": OverallRiskStatus.INCOMPLETE,
        "clear": OverallRiskStatus.CLEAR,
        "flagged": OverallRiskStatus.FLAGGED,
        "unknown": OverallRiskStatus.UNKNOWN,
    }
    return mapping.get(cat, OverallRiskStatus.UNKNOWN)


def map_status_to_risk_category(status: OverallRiskStatus) -> str:
    """Maps an OverallRiskStatus enum value back to standard category string."""
    mapping = {
        OverallRiskStatus.LOW_RISK: "low_risk",
        OverallRiskStatus.NEEDS_REVIEW: "needs_review",
        OverallRiskStatus.HIGH_RISK: "high_risk",
        OverallRiskStatus.BLOCKED: "blocked",
        OverallRiskStatus.INCOMPLETE: "incomplete",
        OverallRiskStatus.CLEAR: "low_risk",
        OverallRiskStatus.FLAGGED: "high_risk",
        OverallRiskStatus.UNKNOWN: "incomplete",
    }
    return mapping.get(status, "needs_review")

class MonetizationAssessment(Base, TimestampMixin):
    __tablename__ = "monetization_assessments"

    id = Column(Integer, primary_key=True, index=True)
    video_project_id = Column(Integer, ForeignKey(VideoProject.id), nullable=False, index=True)
    execution_status = Column(SAEnum(ExecutionStatus), default=ExecutionStatus.QUEUED, nullable=False)
    overall_risk = Column(SAEnum(OverallRiskStatus), default=OverallRiskStatus.UNKNOWN, nullable=False)
    # optional aggregate score 0.0-1.0
    risk_score = Column(Integer, default=0)  # keep simple int percent
    # human review status separate from execution status
    review_status = Column(SAEnum(ReviewStatus), default=ReviewStatus.PENDING, nullable=False)

    # relationships
    video_project = relationship("VideoProject", back_populates="monetization_assessments")
    platform_assessments = relationship("PlatformAssessment", back_populates="assessment", cascade="all, delete-orphan")
    reviews = relationship("AssessmentReview", back_populates="assessment", cascade="all, delete-orphan")
    interruption_finding = relationship("AssessmentInterruptionFinding", uselist=False, back_populates="assessment", cascade="all, delete-orphan")

class PlatformAssessment(Base, TimestampMixin):
    __tablename__ = "platform_assessments"

    id = Column(Integer, primary_key=True, index=True)
    assessment_id = Column(Integer, ForeignKey(MonetizationAssessment.id), nullable=False, index=True)
    platform = Column(String(50), nullable=False)  # could use PlatformType enum values
    execution_status = Column(SAEnum(ExecutionStatus), default=ExecutionStatus.QUEUED, nullable=False)

    assessment = relationship("MonetizationAssessment", back_populates="platform_assessments")
    findings = relationship("MonetizationFinding", back_populates="platform_assessment", cascade="all, delete-orphan")

class MonetizationFinding(Base, TimestampMixin):
    __tablename__ = "monetization_findings"

    id = Column(Integer, primary_key=True, index=True)
    platform_assessment_id = Column(Integer, ForeignKey(PlatformAssessment.id), nullable=False, index=True)
    severity = Column(SAEnum(FindingSeverity), nullable=False)
    description = Column(Text, nullable=False)
    # optional links to assets / sources
    visual_asset_id = Column(Integer, ForeignKey(VisualAsset.id), nullable=True)
    audio_asset_id = Column(Integer, ForeignKey(AudioAsset.id), nullable=True)
    script_id = Column(Integer, ForeignKey(Script.id), nullable=True)
    policy_source_id = Column(Integer, ForeignKey(PolicySource.id), nullable=True)
    # location within the video (e.g., scene index or timestamp)
    location = Column(String(100), nullable=True)

    resolved = Column(Boolean, default=False)
    resolved_at = Column(DateTime, nullable=True)
    resolution_notes = Column(Text, nullable=True)

    platform_assessment = relationship("PlatformAssessment", back_populates="findings")
    visual_asset = relationship("VisualAsset")
    audio_asset = relationship("AudioAsset")
    script = relationship("Script")
    policy_source = relationship("PolicySource")

class AssessmentReview(Base, TimestampMixin):
    __tablename__ = "assessment_reviews"

    id = Column(Integer, primary_key=True, index=True)
    assessment_id = Column(Integer, ForeignKey(MonetizationAssessment.id), nullable=False, index=True)
    reviewer = Column(String(255), nullable=False)
    status = Column(SAEnum(ReviewStatus), nullable=False)
    notes = Column(Text, nullable=True)

    assessment = relationship("MonetizationAssessment", back_populates="reviews")

class AssessmentInterruptionFinding(Base, TimestampMixin):
    __tablename__ = "assessment_interruption_findings"

    id = Column(Integer, primary_key=True, index=True)
    assessment_id = Column(Integer, ForeignKey(MonetizationAssessment.id), nullable=False, unique=True)
    reason = Column(String(255), nullable=False)
    details = Column(Text, nullable=True)

    assessment = relationship("MonetizationAssessment", back_populates="interruption_finding")

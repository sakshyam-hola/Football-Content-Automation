"""
FootyFlow AI - Policy Intelligence Database Models
Models for tracking official policy sources, historical snapshots, detected changes, and structured rules.
"""
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, Integer, Float, JSON, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from backend.database import Base
from backend.models.base import TimestampMixin


class PolicySource(Base, TimestampMixin):
    """
    Registry of authoritative official platform policy pages.
    """
    __tablename__ = "policy_sources"

    platform = Column(String(50), nullable=False, index=True)      # youtube, instagram, tiktok
    category = Column(String(100), nullable=False, index=True)     # monetization, reused_content, copyright, synthetic_ai, etc.
    name = Column(String(255), nullable=False)
    url = Column(String(500), nullable=False, unique=True, index=True)
    description = Column(Text, nullable=True)
    is_active = Column(Integer, default=1)                         # 1: active, 0: paused
    
    # Crawl telemetry
    last_crawled_at = Column(DateTime, nullable=True)
    last_status = Column(String(50), default="pending")            # pending, success, unchanged, error, unavailable
    last_error = Column(Text, nullable=True)

    # Relationships
    snapshots = relationship("PolicySnapshot", back_populates="source", cascade="all, delete-orphan", order_by="desc(PolicySnapshot.retrieved_at)")
    changes = relationship("PolicyChange", back_populates="source", cascade="all, delete-orphan", order_by="desc(PolicyChange.created_at)")
    rules = relationship("PolicyRule", back_populates="source", cascade="all, delete-orphan")


class PolicySnapshot(Base, TimestampMixin):
    """
    Historical snapshot of an official policy page at a specific point in time.
    Prevents duplicate storage when content hash is unchanged.
    """
    __tablename__ = "policy_snapshots"

    source_id = Column(Integer, ForeignKey("policy_sources.id"), nullable=False, index=True)
    platform = Column(String(50), nullable=False, index=True)
    retrieved_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    content_hash = Column(String(64), nullable=False, index=True)  # SHA-256 of cleaned text
    
    title = Column(String(255), nullable=True)
    cleaned_text = Column(Text, nullable=False)
    raw_html = Column(Text, nullable=True)
    status = Column(String(50), default="success")                 # success, error, unavailable
    error_message = Column(Text, nullable=True)
    char_count = Column(Integer, default=0)
    word_count = Column(Integer, default=0)

    # Relationships
    source = relationship("PolicySource", back_populates="snapshots")
    rules = relationship("PolicyRule", back_populates="snapshot")


class PolicyChange(Base, TimestampMixin):
    """
    Record of detected changes between two snapshots of an official policy source.
    """
    __tablename__ = "policy_changes"

    source_id = Column(Integer, ForeignKey("policy_sources.id"), nullable=False, index=True)
    previous_snapshot_id = Column(Integer, ForeignKey("policy_snapshots.id"), nullable=True)
    current_snapshot_id = Column(Integer, ForeignKey("policy_snapshots.id"), nullable=True)
    
    diff_summary = Column(Text, nullable=False)
    added_sections = Column(JSON, default=list)
    removed_sections = Column(JSON, default=list)
    modified_sections = Column(JSON, default=list)
    
    importance_level = Column(String(20), default="medium")         # low, medium, high, critical
    is_reviewed = Column(Integer, default=0)                        # 0: unreviewed, 1: reviewed
    reviewed_by = Column(String(100), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    verification_status = Column(String(50), default="pending")     # pending, verified, flagged_for_manual_review
    notes = Column(Text, nullable=True)

    # Relationships
    source = relationship("PolicySource", back_populates="changes")


class PolicyRule(Base, TimestampMixin):
    """
    Actionable creator guidance rule extracted from official platform policy.
    Every rule must be traceable to an official source URL.
    """
    __tablename__ = "policy_rules"

    snapshot_id = Column(Integer, ForeignKey("policy_snapshots.id"), nullable=True, index=True)
    source_id = Column(Integer, ForeignKey("policy_sources.id"), nullable=False, index=True)
    platform = Column(String(50), nullable=False, index=True)
    category = Column(String(100), nullable=False, index=True)
    
    rule_description = Column(Text, nullable=False)
    avoid_guidance = Column(Text, nullable=False)                  # What creators should avoid
    do_guidance = Column(Text, nullable=False)                     # What creators should do
    source_url = Column(String(500), nullable=False)
    
    last_verified_date = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    confidence_level = Column(Float, default=0.9)                  # 0.0 to 1.0
    human_verification_status = Column(String(50), default="unreviewed") # unreviewed, verified, rejected
    extracted_by = Column(String(50), default="heuristic")         # ai_ollama, heuristic, manual
    is_active = Column(Integer, default=1)

    # Relationships
    source = relationship("PolicySource", back_populates="rules")
    snapshot = relationship("PolicySnapshot", back_populates="rules")

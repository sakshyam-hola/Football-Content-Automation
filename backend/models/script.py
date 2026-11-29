"""
FootyFlow AI - Script Database Models (Phase 4)
Models for managing generated vertical video scripts, segments, visual directions,
version history, validation results, and Policy Intelligence warnings.
"""
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, Integer, Float, JSON, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from backend.database import Base
from backend.models.base import TimestampMixin


class Script(Base, TimestampMixin):
    """
    Generated short-form vertical football video script.
    Linked to an approved ResearchTopic from Phase 3.
    """
    __tablename__ = "scripts"

    # Reference to approved research topic
    topic_id = Column(Integer, ForeignKey("research_topics.id"), nullable=False, index=True)
    
    # Core Narrative Elements
    title = Column(String(255), nullable=False)
    hook = Column(Text, nullable=False)                          # First 3-second hook
    introduction = Column(Text, nullable=True)                  # Context setup
    main_story = Column(Text, nullable=False)                    # Narrative body
    interesting_detail = Column(Text, nullable=True)            # Verified surprising stat or detail
    conclusion = Column(Text, nullable=False)                   # Ending resolution
    call_to_action = Column(Text, nullable=True)                # Optional, natural CTA
    full_narration = Column(Text, nullable=False)               # Complete voiceover transcript
    
    # Timing & Delivery Pacing
    duration_target_sec = Column(Integer, nullable=False, default=45) # 30, 45, or 60
    estimated_duration_sec = Column(Float, nullable=False, default=45.0)
    word_count = Column(Integer, nullable=False, default=0)
    speaking_rate_wpm = Column(Integer, default=145)            # Words per minute standard
    tone = Column(String(50), default="Conversational & Engaging")
    
    # Versioning & Approval Lifecycle
    version = Column(Integer, default=1)
    is_current = Column(Integer, default=1)                     # 1: current version, 0: superseded
    approval_status = Column(String(50), default="draft", index=True) # draft, approved, rejected
    approval_notes = Column(Text, nullable=True)
    
    # Segment-by-segment Breakdown & Visual Directions
    # segments: [{segment_name, text, est_seconds, order}]
    segments = Column(JSON, default=list)
    
    # visual_directions: [{segment_idx, narration_text, visual_type, visual_description, on_screen_text, transition, approx_duration_sec}]
    visual_directions = Column(JSON, default=list)
    
    # Attribution & Fact Tracking
    # sources: [{name, url, pub_date, claim}]
    sources = Column(JSON, default=list)
    is_rumour = Column(Integer, default=0)                      # 0: confirmed facts, 1: transfer speculation
    verification_status = Column(String(50), default="unverified")
    
    # Validation & Quality Metrics
    # validation_results: {passed: bool, checks: {...}, warnings: [...]}
    validation_results = Column(JSON, default=dict)
    
    # Policy Intelligence Screening
    # policy_warnings: [{category, severity, title, notice, guidance, rule_id}]
    policy_warnings = Column(JSON, default=list)

    # Relationships
    versions = relationship("ScriptVersion", back_populates="script", cascade="all, delete-orphan")


class ScriptVersion(Base, TimestampMixin):
    """
    Historical revision log for regenerated or edited scripts.
    Preserves audit trail of changes before regeneration.
    """
    __tablename__ = "script_versions"

    script_id = Column(Integer, ForeignKey("scripts.id"), nullable=False, index=True)
    version_number = Column(Integer, nullable=False)
    hook = Column(Text, nullable=False)
    full_narration = Column(Text, nullable=False)
    duration_target_sec = Column(Integer, nullable=False)
    word_count = Column(Integer, nullable=False)
    segments = Column(JSON, default=list)
    visual_directions = Column(JSON, default=list)
    regeneration_reason = Column(Text, nullable=True)

    # Relationship
    script = relationship("Script", back_populates="versions")

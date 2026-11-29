"""
FootyFlow AI - Research Database Models (Phase 3)
Models for managing football research sources, category configuration, and verified research topics.
"""
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, Integer, Float, JSON, DateTime
from backend.database import Base
from backend.models.base import TimestampMixin


class ResearchCategoryConfig(Base, TimestampMixin):
    """
    Configurable status for the 12 football research categories.
    Enables users to toggle individual categories on/off and configure priority weights.
    """
    __tablename__ = "research_category_configs"

    category_id = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    is_enabled = Column(Integer, default=1)                        # 1: enabled, 0: disabled
    priority_weight = Column(Float, default=1.0)                  # 0.5 to 2.0


class ResearchSource(Base, TimestampMixin):
    """
    Modular repository of reliable official & reputable sports journalism feeds.
    """
    __tablename__ = "research_sources"

    name = Column(String(150), nullable=False)
    url = Column(String(500), unique=True, index=True, nullable=False)
    source_type = Column(String(50), default="rss")                # rss, web
    category_focus = Column(String(100), default="General Football")
    reliability_tier = Column(String(50), default="tier_1_official") # tier_1_official, tier_1_reputable, tier_2_transfer_hub
    description = Column(Text, nullable=True)
    is_active = Column(Integer, default=1)                         # 1: active, 0: paused
    
    last_fetched_at = Column(DateTime, nullable=True)
    last_status = Column(String(50), default="pending")            # pending, success, unchanged, error
    last_error = Column(Text, nullable=True)


class ResearchTopic(Base, TimestampMixin):
    """
    Researched football narrative discovered and verified for short-form video production.
    Supports fact verification, claim tracking, multiple video angles, and Policy Intelligence checks.
    """
    __tablename__ = "research_topics"

    title = Column(String(255), nullable=False)
    competition = Column(String(100), default="General Football")
    category = Column(String(100), default="Breaking Football News")
    category_id = Column(String(50), default="breaking_news", index=True)
    
    # Entity Extraction
    primary_entity = Column(String(150), nullable=True)            # Key subject (e.g. "Kylian Mbappé")
    entities = Column(JSON, default=list)                          # List of all extracted clubs, players, managers
    
    # Story Content & Deduplication
    summary = Column(Text, nullable=True)
    content_hash = Column(String(64), nullable=True, index=True)   # SHA-256 for duplicate elimination
    publication_date = Column(DateTime, nullable=True)
    
    # Transparent 6-Factor Interest Score (0.0 - 10.0)
    trend_score = Column(Float, default=7.5)
    score_breakdown = Column(JSON, default=dict)
    
    # Fact Verification & Speculation / Rumour Labeling
    is_rumour = Column(Integer, default=0)                         # 0: confirmed fact, 1: transfer rumour / unconfirmed
    verification_status = Column(String(50), default="unverified") # verified_multi_source, single_source, speculation, unverified
    claim_evidence = Column(JSON, default=list)                    # List of claims with evidence quotes and source links
    
    # AI Topic Generation (Original Video Angles)
    video_angles = Column(JSON, default=list)                      # List of 2-4 distinct creative vertical angles
    
    # Policy Intelligence Integration
    policy_flags = Column(JSON, default=list)                      # Safety notes & copyright/asset precautions
    
    # Attribution
    sources = Column(JSON, default=list)                           # List of source objects {name, url, pub_date}
    
    # Lifecycle & Workflow
    approval_status = Column(String(50), default="pending", index=True) # pending, approved, rejected
    approval_notes = Column(Text, nullable=True)
    is_used = Column(Integer, default=0)                           # 0: unused, 1: converted to script

"""
Content and Football Media Models.
"""
from enum import Enum
from sqlalchemy import Column, String, Text, Integer, Float, JSON
from backend.database import Base
from backend.models.base import TimestampMixin


class PlatformType(str, Enum):
    YOUTUBE_SHORTS = "youtube_shorts"
    INSTAGRAM_REELS = "instagram_reels"
    TIKTOK = "tiktok"


class ContentStatus(str, Enum):
    RESEARCHED = "researched"
    SCRIPTED = "scripted"
    VOICED = "voiced"
    RENDERED = "rendered"
    POLICY_APPROVED = "policy_approved"
    POLICY_FLAGGED = "policy_flagged"
    READY_TO_PUBLISH = "ready_to_publish"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class ResearchTopic(Base, TimestampMixin):
    __tablename__ = "research_topics"

    title = Column(String(255), nullable=False)
    competition = Column(String(100), default="General Football")  # e.g., Champions League, Premier League
    category = Column(String(100), default="Tactics / Analysis")   # Transfer, Rivalry, Historic, Tactical
    trend_score = Column(Float, default=7.5)                       # 1.0 to 10.0
    summary = Column(Text, nullable=True)
    sources = Column(JSON, default=list)                           # List of URLs or source names
    is_used = Column(Integer, default=0)                           # 0: unused, 1: converted to script


class ContentItem(Base, TimestampMixin):
    __tablename__ = "content_items"

    title = Column(String(255), nullable=False)
    hook = Column(String(255), nullable=True)                      # First 3-second hook line
    script_body = Column(Text, nullable=True)                      # Full voiceover narration
    call_to_action = Column(String(255), nullable=True)            # Closing CTA
    target_platform = Column(String(50), default=PlatformType.YOUTUBE_SHORTS.value)
    duration_estimate_sec = Column(Integer, default=45)            # Target duration
    status = Column(String(50), default=ContentStatus.RESEARCHED.value)
    
    # Media paths
    voice_audio_path = Column(String(500), nullable=True)
    visual_assets = Column(JSON, default=list)
    video_output_path = Column(String(500), nullable=True)
    
    # Safety & Compliance Checks
    monetization_cleared = Column(Integer, default=0)              # 0: pending, 1: safe, -1: flagged
    monetization_notes = Column(Text, nullable=True)
    copyright_risk_score = Column(Float, default=0.0)              # 0.0 (low) to 1.0 (high)


class VideoJob(Base, TimestampMixin):
    __tablename__ = "video_jobs"

    content_id = Column(Integer, nullable=False, index=True)
    job_status = Column(String(50), default="pending")             # pending, rendering, completed, failed
    progress_percent = Column(Integer, default=0)
    resolution = Column(String(20), default="1080x1920")           # 9:16 vertical short-form format
    fps = Column(Integer, default=30)
    output_filename = Column(String(255), nullable=True)
    error_message = Column(Text, nullable=True)

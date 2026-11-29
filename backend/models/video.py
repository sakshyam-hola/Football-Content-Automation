"""
FootyFlow AI - Visual & Video Production Database Models (Phase 6)
Models for managing vertical video projects, storyboard scenes, visual assets,
render jobs, video outputs, and reusable video templates.
"""
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, Integer, Float, JSON, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from backend.database import Base
from backend.models.base import TimestampMixin


class VideoTemplate(Base, TimestampMixin):
    """
    Reusable vertical video style template (Documentary, Statistics, Tactical Analysis).
    """
    __tablename__ = "video_templates"

    template_key = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String(50), default="football_content")
    
    # Style configuration: {colors, font_family, transitions, subtitle_style, layout_defaults}
    style_config = Column(JSON, default=dict)
    is_default = Column(Integer, default=0)
    is_active = Column(Integer, default=1)

    # Relationships
    projects = relationship("VideoProject", back_populates="template")


class VisualAsset(Base, TimestampMixin):
    """
    Catalog of visual assets (graphics, player cards, diagrams, licensed b-roll/images, audio bgm).
    Enforces copyright & license provenance tracking.
    """
    __tablename__ = "visual_assets"

    title = Column(String(200), nullable=False)
    # asset_type: "graphic_card", "player_card", "stat_card", "pitch_diagram", "image", "video", "background", "audio_bgm"
    asset_type = Column(String(50), nullable=False, index=True)
    file_path = Column(String(500), nullable=False)
    thumbnail_path = Column(String(500), nullable=True)
    mime_type = Column(String(50), default="image/png")
    file_size_bytes = Column(Integer, default=0)
    width = Column(Integer, default=1080)
    height = Column(Integer, default=1920)
    duration_sec = Column(Float, default=0.0)

    # Provenance & Copyright Licensing Metadata
    # source_type: "synthetic_generated", "creator_upload", "licensed_stock", "external_documented"
    source_type = Column(String(50), default="synthetic_generated", index=True)
    source_url = Column(String(500), nullable=True)
    # license_type: "original_generated", "creator_owned", "commercial_licensed", "creative_commons_cc_by", "public_domain", "license_unverified"
    license_type = Column(String(50), default="original_generated", index=True)
    attribution = Column(Text, nullable=True)
    # verification_status: "verified", "license_unverified", "flagged"
    verification_status = Column(String(50), default="verified", index=True)
    policy_warnings = Column(JSON, default=list)
    tags = Column(JSON, default=list)

    # Relationships
    scenes = relationship("StoryboardScene", back_populates="visual_asset")


class VideoProject(Base, TimestampMixin):
    """
    Master video production project binding an approved script, approved narration audio,
    storyboard scenes, rendering configurations, and final exports.
    """
    __tablename__ = "video_projects"

    title = Column(String(255), nullable=False)
    script_id = Column(Integer, ForeignKey("scripts.id"), nullable=False, index=True)
    audio_asset_id = Column(Integer, ForeignKey("audio_assets.id"), nullable=False, index=True)
    template_id = Column(Integer, ForeignKey("video_templates.id"), nullable=True, index=True)

    # Format & Dimensions (9:16 Vertical Video)
    aspect_ratio = Column(String(20), default="9:16")
    resolution_width = Column(Integer, default=1080)
    resolution_height = Column(Integer, default=1920)
    fps = Column(Integer, default=30)
    target_duration_sec = Column(Float, default=45.0)

    # Lifecycle Status: "draft", "storyboard_ready", "rendering", "completed", "failed", "approved", "rejected"
    status = Column(String(50), default="draft", index=True)
    approval_status = Column(String(50), default="pending", index=True)
    approval_notes = Column(Text, nullable=True)

    # Custom theme and styling options
    # settings: {theme_color: "#00FF87", bg_color: "#0D1117", font_family: "Arial", watermark: bool, bgm_volume: 0.15, ...}
    settings = Column(JSON, default=dict)
    # policy_compliance: {all_assets_verified: bool, warnings: [...], requires_review: bool}
    policy_compliance = Column(JSON, default=dict)

    # Relationships
    template = relationship("VideoTemplate", back_populates="projects")
    scenes = relationship("StoryboardScene", back_populates="project", cascade="all, delete-orphan", order_by="StoryboardScene.scene_order")
    render_jobs = relationship("RenderJob", back_populates="project", cascade="all, delete-orphan", order_by="RenderJob.id.desc()")
    outputs = relationship("VideoOutput", back_populates="project", cascade="all, delete-orphan", order_by="VideoOutput.id.desc()")
    monetization_assessments = relationship("MonetizationAssessment", back_populates="video_project", cascade="all, delete-orphan")
    publishing_jobs = relationship("PublishingJob", back_populates="video_project", cascade="all, delete-orphan")


class StoryboardScene(Base, TimestampMixin):
    """
    Individual scene in the visual storyboard synchronized with audio segment timing.
    """
    __tablename__ = "storyboard_scenes"

    project_id = Column(Integer, ForeignKey("video_projects.id"), nullable=False, index=True)
    scene_order = Column(Integer, nullable=False)                # 1, 2, 3...
    segment_idx = Column(Integer, nullable=False, default=1)     # Reference to script/audio segment
    segment_name = Column(String(50), default="hook")           # hook, intro, main_story, climax, conclusion, cta

    # Timing in Seconds
    start_time_sec = Column(Float, nullable=False, default=0.0)
    end_time_sec = Column(Float, nullable=False, default=5.0)
    duration_sec = Column(Float, nullable=False, default=5.0)

    # Narration & Visual Narrative
    narration_text = Column(Text, nullable=False)
    visual_description = Column(Text, nullable=True)
    # visual_type: "stat_card", "player_card", "club_comparison", "pitch_diagram", "tactical_arrow", "timeline", "title_headline", "background_video", "custom_image"
    visual_type = Column(String(50), default="title_headline")
    # suggested_animation: "ken_burns_zoom_in", "ken_burns_zoom_out", "pan_left", "pan_right", "static", "pulse"
    suggested_animation = Column(String(50), default="ken_burns_zoom_in")
    # transition_type: "fade", "wipe_left", "slide_up", "crossfade", "cut"
    transition_type = Column(String(50), default="fade")

    # Subtitles & On-screen Text
    subtitle_text = Column(Text, nullable=True)
    headline_text = Column(String(200), nullable=True)

    # Asset Reference & Generated Visual File
    asset_id = Column(Integer, ForeignKey("visual_assets.id"), nullable=True)
    generated_asset_path = Column(String(500), nullable=True)

    # Custom Layout Configuration for Graphic Card Renderers
    # layout_config: {player_name, stat_label, stat_value, team_a, team_b, pitch_formation, etc.}
    layout_config = Column(JSON, default=dict)

    # Relationships
    project = relationship("VideoProject", back_populates="scenes")
    visual_asset = relationship("VisualAsset", back_populates="scenes")


class RenderJob(Base, TimestampMixin):
    """
    Background rendering execution job tracking progress, hardware profile, and logs.
    """
    __tablename__ = "render_jobs"

    project_id = Column(Integer, ForeignKey("video_projects.id"), nullable=False, index=True)
    # status: "queued", "processing", "completed", "failed", "cancelled"
    status = Column(String(50), default="queued", index=True)
    progress_percent = Column(Integer, default=0)
    stage = Column(String(100), default="queued")
    error_message = Column(Text, nullable=True)

    # Hardware profile: "cpu_libx264", "gpu_nvenc"
    hardware_mode = Column(String(50), default="cpu_libx264")
    is_preview = Column(Integer, default=0)                      # 1: 540x960 fast preview, 0: 1080x1920 master
    retry_count = Column(Integer, default=0)

    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    execution_time_sec = Column(Float, default=0.0)

    # Detailed metadata: {ffmpeg_cmd: str, fps_achieved: float, output_path: str, ...}
    render_metadata = Column(JSON, default=dict)

    # Relationship
    project = relationship("VideoProject", back_populates="render_jobs")


class VideoOutput(Base, TimestampMixin):
    """
    Rendered video export file with full technical specifications and approval status.
    """
    __tablename__ = "video_outputs"

    project_id = Column(Integer, ForeignKey("video_projects.id"), nullable=False, index=True)
    render_job_id = Column(Integer, ForeignKey("render_jobs.id"), nullable=True, index=True)

    file_path = Column(String(500), nullable=False)
    thumbnail_path = Column(String(500), nullable=True)
    resolution = Column(String(20), default="1080x1920")
    aspect_ratio = Column(String(20), default="9:16")
    fps = Column(Integer, default=30)
    video_codec = Column(String(20), default="h264")
    audio_codec = Column(String(20), default="aac")
    duration_sec = Column(Float, default=0.0)
    file_size_bytes = Column(Integer, default=0)

    is_preview = Column(Integer, default=0)
    approval_status = Column(String(50), default="pending", index=True) # pending, approved, rejected
    approval_notes = Column(Text, nullable=True)

    # Relationship
    project = relationship("VideoProject", back_populates="outputs")

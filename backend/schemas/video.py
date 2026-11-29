"""
FootyFlow AI - Visual & Video Production Schemas (Phase 6)
Pydantic v2 schemas for video projects, storyboard scenes, visual assets,
render jobs, and templates.
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


# ---------------------------------------------------------
# Video Template Schemas
# ---------------------------------------------------------

class VideoTemplateBase(BaseModel):
    template_key: str
    name: str
    description: Optional[str] = None
    category: str = "football_content"
    style_config: Dict[str, Any] = Field(default_factory=dict)
    is_default: int = 0
    is_active: int = 1


class VideoTemplateResponse(VideoTemplateBase):
    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


class VideoTemplateUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    style_config: Optional[Dict[str, Any]] = None
    is_default: Optional[int] = None
    is_active: Optional[int] = None


# ---------------------------------------------------------
# Visual Asset Schemas
# ---------------------------------------------------------

class VisualAssetBase(BaseModel):
    title: str
    asset_type: str = "graphic_card" # graphic_card, player_card, stat_card, pitch_diagram, image, video, background, audio_bgm
    file_path: str
    thumbnail_path: Optional[str] = None
    mime_type: str = "image/png"
    file_size_bytes: int = 0
    width: int = 1080
    height: int = 1920
    duration_sec: float = 0.0
    source_type: str = "synthetic_generated" # synthetic_generated, creator_upload, licensed_stock, external_documented
    source_url: Optional[str] = None
    license_type: str = "original_generated" # original_generated, creator_owned, commercial_licensed, creative_commons_cc_by, public_domain, license_unverified
    attribution: Optional[str] = None
    verification_status: str = "verified" # verified, license_unverified, flagged
    policy_warnings: List[Dict[str, Any]] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)


class VisualAssetCreate(BaseModel):
    title: str
    asset_type: str
    source_type: str = "creator_upload"
    license_type: str = "creator_owned"
    attribution: Optional[str] = None
    tags: List[str] = Field(default_factory=list)


class VisualAssetResponse(VisualAssetBase):
    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


class VisualAssetUpdate(BaseModel):
    title: Optional[str] = None
    license_type: Optional[str] = None
    attribution: Optional[str] = None
    verification_status: Optional[str] = None
    policy_warnings: Optional[List[Dict[str, Any]]] = None
    tags: Optional[List[str]] = None


# ---------------------------------------------------------
# Storyboard Scene Schemas
# ---------------------------------------------------------

class StoryboardSceneBase(BaseModel):
    scene_order: int
    segment_idx: int = 1
    segment_name: str = "hook"
    start_time_sec: float
    end_time_sec: float
    duration_sec: float
    narration_text: str
    visual_description: Optional[str] = None
    visual_type: str = "title_headline"
    suggested_animation: str = "ken_burns_zoom_in"
    transition_type: str = "fade"
    subtitle_text: Optional[str] = None
    headline_text: Optional[str] = None
    asset_id: Optional[int] = None
    generated_asset_path: Optional[str] = None
    layout_config: Dict[str, Any] = Field(default_factory=dict)


class StoryboardSceneResponse(StoryboardSceneBase):
    id: int
    project_id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


class StoryboardSceneUpdate(BaseModel):
    visual_description: Optional[str] = None
    visual_type: Optional[str] = None
    suggested_animation: Optional[str] = None
    transition_type: Optional[str] = None
    subtitle_text: Optional[str] = None
    headline_text: Optional[str] = None
    asset_id: Optional[int] = None
    layout_config: Optional[Dict[str, Any]] = None
    start_time_sec: Optional[float] = None
    end_time_sec: Optional[float] = None


# ---------------------------------------------------------
# Video Project Schemas
# ---------------------------------------------------------

class VideoProjectCreate(BaseModel):
    script_id: int
    audio_asset_id: int
    template_key: Optional[str] = "documentary"
    title: Optional[str] = None
    resolution_width: int = 1080
    resolution_height: int = 1920
    fps: int = 30
    settings: Dict[str, Any] = Field(default_factory=dict)


class VideoProjectUpdate(BaseModel):
    title: Optional[str] = None
    template_id: Optional[int] = None
    status: Optional[str] = None
    approval_status: Optional[str] = None
    approval_notes: Optional[str] = None
    settings: Optional[Dict[str, Any]] = None


class VideoProjectResponse(BaseModel):
    id: int
    title: str
    script_id: int
    audio_asset_id: int
    template_id: Optional[int] = None
    aspect_ratio: str = "9:16"
    resolution_width: int = 1080
    resolution_height: int = 1920
    fps: int = 30
    target_duration_sec: float
    status: str
    approval_status: str
    approval_notes: Optional[str] = None
    settings: Dict[str, Any] = Field(default_factory=dict)
    policy_compliance: Dict[str, Any] = Field(default_factory=dict)
    scenes: List[StoryboardSceneResponse] = Field(default_factory=list)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------
# Render Job Schemas
# ---------------------------------------------------------

class RenderJobCreate(BaseModel):
    project_id: int
    is_preview: bool = False
    hardware_mode: Optional[str] = "cpu_libx264" # "cpu_libx264" or "gpu_nvenc"


class RenderJobResponse(BaseModel):
    id: int
    project_id: int
    status: str
    progress_percent: int
    stage: str
    error_message: Optional[str] = None
    hardware_mode: str
    is_preview: int
    retry_count: int
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    execution_time_sec: float = 0.0
    render_metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------
# Video Output Schemas
# ---------------------------------------------------------

class VideoOutputResponse(BaseModel):
    id: int
    project_id: int
    render_job_id: Optional[int] = None
    file_path: str
    thumbnail_path: Optional[str] = None
    resolution: str
    aspect_ratio: str
    fps: int
    video_codec: str
    audio_codec: str
    duration_sec: float
    file_size_bytes: int
    is_preview: int
    approval_status: str
    approval_notes: Optional[str] = None
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


class VideoApprovalUpdate(BaseModel):
    approval_status: str # "approved", "rejected", "pending"
    approval_notes: Optional[str] = None

"""
FootyFlow AI - Publishing Agent Schemas (Phase 8 – Stage 1)
Pydantic schemas for social account connection, multi-platform publishing jobs,
and platform publication statuses.

SECURITY RULE:
Never expose encrypted or decrypted access/refresh tokens in response models.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict

from backend.models.publishing import (
    PublishingPlatform,
    AccountStatus,
    JobExecutionStatus,
    PublicationStatus,
)


# --------------------------------------------------------------------------
# 1. SocialAccount Schemas
# --------------------------------------------------------------------------

class SocialAccountCreate(BaseModel):
    """Payload to register or connect a social account with OAuth tokens."""
    platform: PublishingPlatform
    platform_account_id: str = Field(..., min_length=1, max_length=100)
    account_name: str = Field(..., min_length=1, max_length=255)
    access_token: str = Field(..., min_length=1, description="Plaintext token to be encrypted before persistence")
    refresh_token: Optional[str] = Field(None, description="Plaintext refresh token to be encrypted")
    token_expiry: Optional[datetime] = None
    scopes: List[str] = Field(default_factory=list, description="Authorized OAuth scopes")
    is_mock: bool = Field(default=False, description="True if mock channel adapter for testing")

    model_config = ConfigDict(use_enum_values=True)


class SocialAccountResponse(BaseModel):
    """Public account metadata. Strictly excludes access and refresh tokens."""
    id: int
    platform: str
    platform_account_id: str
    account_name: str
    token_expiry: Optional[datetime] = None
    scopes: List[str] = Field(default_factory=list)
    account_status: str
    is_mock: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)


# --------------------------------------------------------------------------
# 2. PlatformPublication Schemas
# --------------------------------------------------------------------------

class PlatformPublicationResponse(BaseModel):
    """Status and permalink metadata for publication to a specific platform."""
    id: int
    publishing_job_id: int
    social_account_id: Optional[int] = None
    platform: str
    platform_post_id: Optional[str] = None
    published_url: Optional[str] = None
    publication_status: str
    platform_error_code: Optional[str] = None
    platform_error_message: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)


# --------------------------------------------------------------------------
# 3. Publishing Metadata & Options Schema
# --------------------------------------------------------------------------

class PublishingMetadata(BaseModel):
    """Platform-agnostic metadata and configuration for video publication."""
    title: str = Field(..., min_length=1, max_length=255, description="Title for YouTube / platform feed")
    caption: str = Field(..., min_length=1, max_length=5000, description="Full description or caption text")
    hashtags: List[str] = Field(default_factory=list, description="List of hashtags e.g. ['#Shorts', '#Football']")
    privacy_level: str = Field(default="public", description="public, unlisted, private")
    platform_options: Dict[str, Any] = Field(
        default_factory=dict,
        description="Platform-specific flags e.g. made_for_kids, share_to_feed, tiktok_post_mode",
    )

    model_config = ConfigDict(use_enum_values=True)


# --------------------------------------------------------------------------
# 4. PublishingJob Schemas
# --------------------------------------------------------------------------

class PublishingJobCreate(BaseModel):
    """Request payload to authorize and enqueue a multi-platform publishing job."""
    video_project_id: int
    platforms: List[str] = Field(..., min_length=1, description="Target platforms e.g. ['youtube_shorts', 'tiktok']")
    metadata: PublishingMetadata
    scheduled_at: Optional[datetime] = None
    requested_by: str = Field(..., min_length=1, max_length=255, description="Authorized username/editor")
    idempotency_key: Optional[str] = Field(None, max_length=128, description="Unique client idempotency token")

    model_config = ConfigDict(use_enum_values=True)


class PublishingJobResponse(BaseModel):
    """Summary of an enqueued or executed publishing job."""
    id: int
    video_project_id: int
    requested_by: str
    execution_status: str
    scheduled_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    idempotency_key: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    publications: List[PlatformPublicationResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)


class PublishingJobDetail(PublishingJobResponse):
    """Detailed view of a publishing job including full publication breakdown."""
    pass


# --------------------------------------------------------------------------
# 5. Queue Telemetry Schema
# --------------------------------------------------------------------------

class PublishingQueueStatus(BaseModel):
    """Runtime telemetry for the asynchronous publishing worker queue."""
    active_jobs: int
    queue_length: int
    worker_capacity: int
    max_queue_size: int
    is_mock_mode: bool = True
    last_run: Optional[datetime] = None

    model_config = ConfigDict(use_enum_values=True)


# Forward references resolution
PublishingJobResponse.model_rebuild()
PublishingJobDetail.model_rebuild()

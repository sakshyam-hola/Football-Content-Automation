"""
FootyFlow AI - Publishing Platform Adapter Base Interface (Phase 8 – Stage 2)
Defines the standard contract for all social media publishing adapters.
Provides strict request/response data models ensuring unified behavior across platforms.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional, List, Dict, Any, Tuple
from pydantic import BaseModel, Field

from backend.models.publishing import PublicationStatus, PublishingPlatform


class AdapterPublishRequest(BaseModel):
    """Normalized payload delivered to a platform adapter for upload/publishing."""
    video_path: str = Field(..., description="Absolute path to the rendered video file")
    title: str = Field(..., min_length=1, description="Publication title")
    caption: str = Field(..., description="Description or caption")
    hashtags: List[str] = Field(default_factory=list, description="List of hashtags")
    privacy_level: str = Field(default="public", description="public, unlisted, private")
    platform_options: Dict[str, Any] = Field(
        default_factory=dict,
        description="Platform-specific parameters (e.g. tiktok_post_mode, simulate_failure, simulate_processing)",
    )
    scheduled_at: Optional[datetime] = Field(default=None, description="Optional scheduled release timestamp")
    account_id: str = Field(..., description="Target platform account ID")
    account_name: str = Field(..., description="Target account display name")
    is_mock: bool = Field(default=True, description="True if simulated mock adapter")


class AdapterPublishResponse(BaseModel):
    """Result returned by a platform adapter after initiating upload or publishing."""
    success: bool = Field(..., description="True if the request was accepted or published successfully")
    platform: str = Field(..., description="Platform identifier")
    platform_post_id: Optional[str] = Field(default=None, description="Unique post/video ID assigned by platform")
    published_url: Optional[str] = Field(default=None, description="Direct permalink to published post or draft")
    status: str = Field(default=PublicationStatus.PENDING.value, description="Current publication status")
    error_code: Optional[str] = Field(default=None, description="Standardized error code on failure")
    error_message: Optional[str] = Field(default=None, description="Human-readable failure details")
    raw_response: Dict[str, Any] = Field(default_factory=dict, description="Platform-specific diagnostic response payload")
    is_mock: bool = Field(default=True, description="Explicit flag indicating mock execution")


class AdapterStatusResponse(BaseModel):
    """Result returned when polling the processing/publication status of an existing upload."""
    platform_post_id: str = Field(..., description="Platform video/post identifier")
    status: str = Field(..., description="Current status: pending, processing, published, failed")
    published_url: Optional[str] = Field(default=None, description="Permalink if post is published")
    error_code: Optional[str] = Field(default=None, description="Error code if processing failed")
    error_message: Optional[str] = Field(default=None, description="Error message if processing failed")
    raw_response: Dict[str, Any] = Field(default_factory=dict, description="Diagnostic payload from platform")
    is_mock: bool = Field(default=True, description="True if mock adapter response")


class BasePublishingAdapter(ABC):
    """
    Abstract contract for social publishing adapters.
    All real and mock platform implementations must fulfill this interface.
    """

    @property
    @abstractmethod
    def platform(self) -> PublishingPlatform:
        """The specific social publishing platform handled by this adapter."""
        pass

    @property
    @abstractmethod
    def is_mock(self) -> bool:
        """Indicates whether this adapter is a mock/simulation adapter."""
        pass

    @abstractmethod
    def validate_request(self, request: AdapterPublishRequest) -> Tuple[bool, List[str]]:
        """
        Validates request parameters prior to upload.
        Returns (is_valid, list_of_error_messages).
        """
        pass

    @abstractmethod
    def upload_media(self, request: AdapterPublishRequest) -> AdapterPublishResponse:
        """
        Initiates the upload and publication sequence.
        Returns an AdapterPublishResponse with post ID, status, and permalink.
        """
        pass

    @abstractmethod
    def check_status(self, platform_post_id: str) -> AdapterStatusResponse:
        """
        Polls the platform for the asynchronous processing state of a video.
        """
        pass

    @abstractmethod
    def get_published_url(self, platform_post_id: str) -> Optional[str]:
        """
        Generates or resolves the published URL permalink for a given post ID.
        """
        pass

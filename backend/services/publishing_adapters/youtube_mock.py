"""
FootyFlow AI - YouTube Shorts Mock Publishing Adapter (Phase 8 – Stage 2)
Simulates YouTube Data API v3 video upload without calling external Google APIs.

Simulation Features:
- Deterministic 11-character mock video IDs ('mock_yt_...').
- Mock URLs using reserved example domain (https://mock.example.com/shorts/{post_id}).
- Configurable simulation modes: success (default), processing, and API quota failure.
- Never contacts YouTube servers or makes live network requests.
"""

import hashlib
from typing import Optional, List, Tuple
from datetime import datetime

from backend.models.publishing import PublicationStatus, PublishingPlatform
from backend.services.publishing_adapters.base import (
    BasePublishingAdapter,
    AdapterPublishRequest,
    AdapterPublishResponse,
    AdapterStatusResponse,
)


class YouTubeMockAdapter(BasePublishingAdapter):
    """Mock adapter for YouTube Shorts publishing."""

    @property
    def platform(self) -> PublishingPlatform:
        return PublishingPlatform.YOUTUBE_SHORTS

    @property
    def is_mock(self) -> bool:
        return True

    def validate_request(self, request: AdapterPublishRequest) -> Tuple[bool, List[str]]:
        """Validates YouTube Shorts constraints."""
        errors: List[str] = []

        if not request.title or not request.title.strip():
            errors.append("YouTube Shorts requires a non-empty title.")
        elif len(request.title) > 100:
            errors.append(f"YouTube title exceeds 100 characters ({len(request.title)}).")

        if len(request.caption) > 5000:
            errors.append(f"YouTube description exceeds 5000 characters ({len(request.caption)}).")

        valid_privacy = ("public", "unlisted", "private")
        if request.privacy_level.lower() not in valid_privacy:
            errors.append(f"Invalid privacy level '{request.privacy_level}'. Expected one of {valid_privacy}.")

        return (len(errors) == 0, errors)

    def upload_media(self, request: AdapterPublishRequest) -> AdapterPublishResponse:
        """
        Simulates video upload to YouTube Shorts.
        Generates deterministic 11-char video ID matching YouTube standard length.
        """
        is_valid, validation_errors = self.validate_request(request)
        if not is_valid:
            return AdapterPublishResponse(
                success=False,
                platform=self.platform.value,
                status=PublicationStatus.FAILED.value,
                error_code="VALIDATION_FAILED",
                error_message="; ".join(validation_errors),
                raw_response={"validation_errors": validation_errors},
                is_mock=True,
            )

        # Simulated failure mode
        options = request.platform_options or {}
        if options.get("simulate_failure"):
            err_code = options.get("failure_code", "MOCK_YOUTUBE_QUOTA_EXCEEDED")
            err_msg = options.get("failure_message", "Simulated YouTube API upload quota exceeded.")
            return AdapterPublishResponse(
                success=False,
                platform=self.platform.value,
                status=PublicationStatus.FAILED.value,
                error_code=err_code,
                error_message=err_msg,
                raw_response={"simulated": True, "error": err_code, "mock_adapter": "YouTubeMockAdapter"},
                is_mock=True,
            )

        # Deterministic mock post ID based on title and account
        seed = f"{request.title}:{request.account_id}:{request.video_path}"
        suffix = hashlib.sha256(seed.encode("utf-8")).hexdigest()[:8]
        post_id = f"yt_{suffix}"  # 11 characters total (e.g. 'yt_a1b2c3d4')

        # Check for simulated processing state
        if options.get("simulate_processing"):
            return AdapterPublishResponse(
                success=True,
                platform=self.platform.value,
                platform_post_id=post_id,
                published_url=None,
                status=PublicationStatus.PROCESSING.value,
                raw_response={
                    "simulated": True,
                    "kind": "youtube#video",
                    "id": post_id,
                    "status": {"uploadStatus": "uploaded", "processingStatus": "processing"},
                },
                is_mock=True,
            )

        # Default: Successful instant mock publication
        published_url = self.get_published_url(post_id)
        return AdapterPublishResponse(
            success=True,
            platform=self.platform.value,
            platform_post_id=post_id,
            published_url=published_url,
            status=PublicationStatus.PUBLISHED.value,
            raw_response={
                "simulated": True,
                "kind": "youtube#video",
                "id": post_id,
                "snippet": {"title": request.title, "channelId": request.account_id},
                "status": {"privacyStatus": request.privacy_level, "uploadStatus": "processed"},
            },
            is_mock=True,
        )

    def check_status(self, platform_post_id: str) -> AdapterStatusResponse:
        """Simulates polling YouTube video processing status."""
        if not platform_post_id or not platform_post_id.startswith("yt_"):
            return AdapterStatusResponse(
                platform_post_id=platform_post_id,
                status=PublicationStatus.FAILED.value,
                error_code="INVALID_POST_ID",
                error_message=f"Invalid YouTube mock post ID: '{platform_post_id}'",
                is_mock=True,
            )

        if "fail" in platform_post_id.lower():
            return AdapterStatusResponse(
                platform_post_id=platform_post_id,
                status=PublicationStatus.FAILED.value,
                error_code="PROCESSING_FAILED",
                error_message="Simulated video processing failed during YouTube transcoding.",
                is_mock=True,
            )

        if "proc" in platform_post_id.lower():
            return AdapterStatusResponse(
                platform_post_id=platform_post_id,
                status=PublicationStatus.PROCESSING.value,
                raw_response={"processingStatus": "processing", "partsProcessed": 2, "partsTotal": 5},
                is_mock=True,
            )

        # Default completed status
        return AdapterStatusResponse(
            platform_post_id=platform_post_id,
            status=PublicationStatus.PUBLISHED.value,
            published_url=self.get_published_url(platform_post_id),
            raw_response={"uploadStatus": "processed", "processingStatus": "succeeded"},
            is_mock=True,
        )

    def get_published_url(self, platform_post_id: str) -> Optional[str]:
        """Returns deterministic mock URL using reserved example domain."""
        if not platform_post_id:
            return None
        return f"https://mock.example.com/shorts/{platform_post_id}"

"""
FootyFlow AI - TikTok Mock Publishing Adapter (Phase 8 – Stage 2)
Simulates TikTok Content Posting API v2 for direct publishing and draft inbox uploads.

Simulation Features:
- Distinguishes 'video.publish' (Direct Post to feed) vs 'video.upload' (Draft to Creator Inbox).
- Deterministic mock post IDs ('tt_...').
- Mock URLs using reserved example domain (https://mock.example.com/tiktok/...).
- Never contacts ByteDance / TikTok API endpoints.
"""

import hashlib
from typing import Optional, List, Tuple

from backend.models.publishing import PublicationStatus, PublishingPlatform
from backend.services.publishing_adapters.base import (
    BasePublishingAdapter,
    AdapterPublishRequest,
    AdapterPublishResponse,
    AdapterStatusResponse,
)


class TikTokMockAdapter(BasePublishingAdapter):
    """Mock adapter for TikTok publishing."""

    @property
    def platform(self) -> PublishingPlatform:
        return PublishingPlatform.TIKTOK

    @property
    def is_mock(self) -> bool:
        return True

    def validate_request(self, request: AdapterPublishRequest) -> Tuple[bool, List[str]]:
        """Validates TikTok publishing request and mode options."""
        errors: List[str] = []

        if len(request.caption) > 2200:
            errors.append(f"TikTok caption exceeds 2200 characters ({len(request.caption)}).")

        options = request.platform_options or {}
        post_mode = options.get("tiktok_post_mode", "video.publish")
        if post_mode not in ("video.publish", "video.upload"):
            errors.append(
                f"Unsupported TikTok post mode '{post_mode}'. Supported: 'video.publish', 'video.upload'."
            )

        return (len(errors) == 0, errors)

    def upload_media(self, request: AdapterPublishRequest) -> AdapterPublishResponse:
        """
        Simulates TikTok Content Posting API:
        - 'video.publish' (Direct Post): posts directly to user feed.
        - 'video.upload' (Draft Upload): delivers to user's creator inbox in TikTok app for final edit.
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

        options = request.platform_options or {}
        if options.get("simulate_failure"):
            err_code = options.get("failure_code", "MOCK_TIKTOK_RATE_LIMIT")
            err_msg = options.get("failure_message", "Simulated TikTok direct posting rate limit exceeded.")
            return AdapterPublishResponse(
                success=False,
                platform=self.platform.value,
                status=PublicationStatus.FAILED.value,
                error_code=err_code,
                error_message=err_msg,
                raw_response={"simulated": True, "error": err_code, "mock_adapter": "TikTokMockAdapter"},
                is_mock=True,
            )

        # Deterministic mock post ID
        seed = f"{request.title}:{request.account_id}:{request.caption}"
        suffix = hashlib.sha256(seed.encode("utf-8")).hexdigest()[:10]
        post_id = f"tt_{suffix}"

        post_mode = options.get("tiktok_post_mode", "video.publish")

        if options.get("simulate_processing"):
            return AdapterPublishResponse(
                success=True,
                platform=self.platform.value,
                platform_post_id=post_id,
                published_url=None,
                status=PublicationStatus.PROCESSING.value,
                raw_response={
                    "simulated": True,
                    "publish_id": post_id,
                    "post_mode": post_mode,
                    "status": "PROCESSING_DOWNLOAD",
                    "api": "TikTok Content Posting API v2 (Mock)",
                },
                is_mock=True,
            )

        published_url = self.get_published_url(post_id, post_mode=post_mode)
        return AdapterPublishResponse(
            success=True,
            platform=self.platform.value,
            platform_post_id=post_id,
            published_url=published_url,
            status=PublicationStatus.PUBLISHED.value,
            raw_response={
                "simulated": True,
                "publish_id": post_id,
                "post_mode": post_mode,
                "is_draft": (post_mode == "video.upload"),
                "status": "SUCCESS",
                "api": "TikTok Content Posting API v2 (Mock)",
            },
            is_mock=True,
        )

    def check_status(self, platform_post_id: str) -> AdapterStatusResponse:
        """Simulates checking TikTok post status via /v2/post/publish/status/fetch/."""
        if not platform_post_id or not platform_post_id.startswith("tt_"):
            return AdapterStatusResponse(
                platform_post_id=platform_post_id,
                status=PublicationStatus.FAILED.value,
                error_code="INVALID_POST_ID",
                error_message=f"Invalid TikTok mock post ID: '{platform_post_id}'",
                is_mock=True,
            )

        if "fail" in platform_post_id.lower():
            return AdapterStatusResponse(
                platform_post_id=platform_post_id,
                status=PublicationStatus.FAILED.value,
                error_code="TRANSCODING_FAILED",
                error_message="Simulated TikTok server video transcoding error.",
                is_mock=True,
            )

        if "proc" in platform_post_id.lower():
            return AdapterStatusResponse(
                platform_post_id=platform_post_id,
                status=PublicationStatus.PROCESSING.value,
                raw_response={"status": "PROCESSING_UPLOAD"},
                is_mock=True,
            )

        return AdapterStatusResponse(
            platform_post_id=platform_post_id,
            status=PublicationStatus.PUBLISHED.value,
            published_url=self.get_published_url(platform_post_id),
            raw_response={"status": "SUCCESS"},
            is_mock=True,
        )

    def get_published_url(self, platform_post_id: str, post_mode: str = "video.publish") -> Optional[str]:
        """Returns deterministic mock URL using reserved example domain."""
        if not platform_post_id:
            return None
        if post_mode == "video.upload":
            return f"https://mock.example.com/tiktok/draft/{platform_post_id}"
        return f"https://mock.example.com/tiktok/@creator/video/{platform_post_id}"

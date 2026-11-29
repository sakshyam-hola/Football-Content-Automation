"""
FootyFlow AI - Instagram Reels Mock Publishing Adapter (Phase 8 – Stage 2)
Simulates Meta Graph API Instagram Reels container creation and publishing sequence.

Simulation Features:
- Deterministic mock post IDs ('ig_...').
- Mock URLs using reserved example domain (https://mock.example.com/reel/{post_id}).
- Simulates Meta Graph API 2-step media container lifecycle.
- Never contacts Meta Graph API or Facebook servers.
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


class InstagramMockAdapter(BasePublishingAdapter):
    """Mock adapter for Instagram Reels publishing."""

    @property
    def platform(self) -> PublishingPlatform:
        return PublishingPlatform.INSTAGRAM_REELS

    @property
    def is_mock(self) -> bool:
        return True

    def validate_request(self, request: AdapterPublishRequest) -> Tuple[bool, List[str]]:
        """Validates Instagram Reel constraints."""
        errors: List[str] = []

        if len(request.caption) > 2200:
            errors.append(f"Instagram caption exceeds 2200 characters ({len(request.caption)}).")

        return (len(errors) == 0, errors)

    def upload_media(self, request: AdapterPublishRequest) -> AdapterPublishResponse:
        """
        Simulates two-step Meta Graph API publishing:
        1. POST /{ig-user-id}/media (create reel container)
        2. POST /{ig-user-id}/media_publish (publish container)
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
            err_code = options.get("failure_code", "MOCK_INSTAGRAM_CONTAINER_ERROR")
            err_msg = options.get("failure_message", "Simulated Meta Graph API container initialization error.")
            return AdapterPublishResponse(
                success=False,
                platform=self.platform.value,
                status=PublicationStatus.FAILED.value,
                error_code=err_code,
                error_message=err_msg,
                raw_response={"simulated": True, "error": err_code, "mock_adapter": "InstagramMockAdapter"},
                is_mock=True,
            )

        # Deterministic mock post ID
        seed = f"{request.caption}:{request.account_id}:{request.title}"
        suffix = hashlib.sha256(seed.encode("utf-8")).hexdigest()[:10]
        post_id = f"ig_{suffix}"

        if options.get("simulate_processing"):
            return AdapterPublishResponse(
                success=True,
                platform=self.platform.value,
                platform_post_id=post_id,
                published_url=None,
                status=PublicationStatus.PROCESSING.value,
                raw_response={
                    "simulated": True,
                    "container_id": f"cnt_{suffix}",
                    "status_code": "IN_PROGRESS",
                    "api": "Meta Graph API v21.0 (Mock)",
                },
                is_mock=True,
            )

        published_url = self.get_published_url(post_id)
        return AdapterPublishResponse(
            success=True,
            platform=self.platform.value,
            platform_post_id=post_id,
            published_url=published_url,
            status=PublicationStatus.PUBLISHED.value,
            raw_response={
                "simulated": True,
                "media_id": post_id,
                "container_id": f"cnt_{suffix}",
                "status_code": "FINISHED",
                "api": "Meta Graph API v21.0 (Mock)",
            },
            is_mock=True,
        )

    def check_status(self, platform_post_id: str) -> AdapterStatusResponse:
        """Simulates checking container status via GET /{ig-container-id}?fields=status_code."""
        if not platform_post_id or not platform_post_id.startswith("ig_"):
            return AdapterStatusResponse(
                platform_post_id=platform_post_id,
                status=PublicationStatus.FAILED.value,
                error_code="INVALID_POST_ID",
                error_message=f"Invalid Instagram mock post ID: '{platform_post_id}'",
                is_mock=True,
            )

        if "fail" in platform_post_id.lower():
            return AdapterStatusResponse(
                platform_post_id=platform_post_id,
                status=PublicationStatus.FAILED.value,
                error_code="CONTAINER_PROCESSING_FAILED",
                error_message="Simulated Meta video encoding failed.",
                is_mock=True,
            )

        if "proc" in platform_post_id.lower():
            return AdapterStatusResponse(
                platform_post_id=platform_post_id,
                status=PublicationStatus.PROCESSING.value,
                raw_response={"status_code": "IN_PROGRESS"},
                is_mock=True,
            )

        return AdapterStatusResponse(
            platform_post_id=platform_post_id,
            status=PublicationStatus.PUBLISHED.value,
            published_url=self.get_published_url(platform_post_id),
            raw_response={"status_code": "FINISHED"},
            is_mock=True,
        )

    def get_published_url(self, platform_post_id: str) -> Optional[str]:
        """Returns deterministic mock URL using reserved example domain."""
        if not platform_post_id:
            return None
        return f"https://mock.example.com/reel/{platform_post_id}"

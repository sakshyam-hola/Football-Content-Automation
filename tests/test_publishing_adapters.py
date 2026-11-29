"""
FootyFlow AI - Publishing Platform Adapters Tests (Phase 8 – Stage 2).
Covers:
1. Successful mock upload across YouTube, Instagram, and TikTok.
2. Processing status simulation.
3. Published status verification.
4. Simulated platform failures (quota, container error, rate limit).
5. Deterministic mock identifiers.
6. Mock URLs using clearly distinguishable example domains.
7. TikTok direct publishing ('video.publish') vs draft inbox upload ('video.upload').
8. Unsupported platform handling in registry.
9. Rejection of live mode when PUBLISHING_MOCK_MODE=False.
"""

import pytest
from unittest.mock import patch

from backend.models.publishing import PublishingPlatform, PublicationStatus
from backend.services.publishing_adapters.base import (
    AdapterPublishRequest,
    AdapterPublishResponse,
    AdapterStatusResponse,
)
from backend.services.publishing_adapters.youtube_mock import YouTubeMockAdapter
from backend.services.publishing_adapters.instagram_mock import InstagramMockAdapter
from backend.services.publishing_adapters.tiktok_mock import TikTokMockAdapter
from backend.services.publishing_adapters.registry import (
    PublishingAdapterRegistry,
    adapter_registry,
)


@pytest.fixture
def sample_publish_request():
    return AdapterPublishRequest(
        video_path="temp/test_render_master.mp4",
        title="Epic Tactical Breakdown: Arsenal 4-2-3-1",
        caption="Tactical deep-dive on Arteta's inverted fullbacks #Shorts #Football #Tactics",
        hashtags=["#Shorts", "#Football", "#Tactics"],
        privacy_level="public",
        account_id="channel_12345",
        account_name="FootyFlow Official",
        is_mock=True,
    )


# ==========================================================================
# 1. YouTube Shorts Mock Adapter Tests
# ==========================================================================

def test_youtube_mock_successful_upload(sample_publish_request):
    """YouTube mock adapter returns deterministic 11-char ID and mock URL."""
    adapter = YouTubeMockAdapter()
    assert adapter.is_mock is True
    assert adapter.platform == PublishingPlatform.YOUTUBE_SHORTS

    response = adapter.upload_media(sample_publish_request)
    assert response.success is True
    assert response.is_mock is True
    assert response.status == PublicationStatus.PUBLISHED.value
    assert response.platform_post_id is not None
    assert response.platform_post_id.startswith("yt_")
    # Verify deterministic mock URL
    assert response.published_url == f"https://mock.example.com/shorts/{response.platform_post_id}"


def test_youtube_mock_deterministic_id(sample_publish_request):
    """Same input payload produces identical mock post IDs."""
    adapter = YouTubeMockAdapter()
    res1 = adapter.upload_media(sample_publish_request)
    res2 = adapter.upload_media(sample_publish_request)
    assert res1.platform_post_id == res2.platform_post_id


def test_youtube_mock_simulated_processing(sample_publish_request):
    """Simulating asynchronous processing returns PROCESSING status and None URL."""
    adapter = YouTubeMockAdapter()
    sample_publish_request.platform_options = {"simulate_processing": True}

    response = adapter.upload_media(sample_publish_request)
    assert response.success is True
    assert response.status == PublicationStatus.PROCESSING.value
    assert response.published_url is None

    # Polling status
    status_resp = adapter.check_status(response.platform_post_id)
    assert status_resp.status == PublicationStatus.PUBLISHED.value
    assert status_resp.published_url is not None


def test_youtube_mock_simulated_failure(sample_publish_request):
    """Simulating API quota failure returns FAILED status and error code."""
    adapter = YouTubeMockAdapter()
    sample_publish_request.platform_options = {"simulate_failure": True}

    response = adapter.upload_media(sample_publish_request)
    assert response.success is False
    assert response.status == PublicationStatus.FAILED.value
    assert response.error_code == "MOCK_YOUTUBE_QUOTA_EXCEEDED"
    assert "quota exceeded" in response.error_message.lower()


# ==========================================================================
# 2. Instagram Reels Mock Adapter Tests
# ==========================================================================

def test_instagram_mock_successful_upload(sample_publish_request):
    """Instagram mock adapter simulates two-step container publishing."""
    adapter = InstagramMockAdapter()
    assert adapter.is_mock is True
    assert adapter.platform == PublishingPlatform.INSTAGRAM_REELS

    response = adapter.upload_media(sample_publish_request)
    assert response.success is True
    assert response.is_mock is True
    assert response.status == PublicationStatus.PUBLISHED.value
    assert response.platform_post_id.startswith("ig_")
    assert response.published_url == f"https://mock.example.com/reel/{response.platform_post_id}"
    assert response.raw_response.get("status_code") == "FINISHED"


def test_instagram_mock_simulated_failure(sample_publish_request):
    """Simulated container failure returns proper error information."""
    adapter = InstagramMockAdapter()
    sample_publish_request.platform_options = {"simulate_failure": True}

    response = adapter.upload_media(sample_publish_request)
    assert response.success is False
    assert response.status == PublicationStatus.FAILED.value
    assert "CONTAINER_ERROR" in response.error_code


# ==========================================================================
# 3. TikTok Mock Adapter Tests
# ==========================================================================

def test_tiktok_mock_direct_post(sample_publish_request):
    """TikTok adapter with 'video.publish' mode simulates direct feed publishing."""
    adapter = TikTokMockAdapter()
    sample_publish_request.platform_options = {"tiktok_post_mode": "video.publish"}

    response = adapter.upload_media(sample_publish_request)
    assert response.success is True
    assert response.status == PublicationStatus.PUBLISHED.value
    assert response.platform_post_id.startswith("tt_")
    assert "/tiktok/@creator/video/" in response.published_url
    assert response.raw_response.get("is_draft") is False


def test_tiktok_mock_draft_upload(sample_publish_request):
    """TikTok adapter with 'video.upload' mode simulates Creator Inbox draft upload."""
    adapter = TikTokMockAdapter()
    sample_publish_request.platform_options = {"tiktok_post_mode": "video.upload"}

    response = adapter.upload_media(sample_publish_request)
    assert response.success is True
    assert response.status == PublicationStatus.PUBLISHED.value
    assert response.platform_post_id.startswith("tt_")
    assert "/tiktok/draft/" in response.published_url
    assert response.raw_response.get("is_draft") is True


def test_tiktok_mock_simulated_failure(sample_publish_request):
    """Simulated rate limit returns failure status."""
    adapter = TikTokMockAdapter()
    sample_publish_request.platform_options = {"simulate_failure": True}

    response = adapter.upload_media(sample_publish_request)
    assert response.success is False
    assert response.status == PublicationStatus.FAILED.value
    assert response.error_code == "MOCK_TIKTOK_RATE_LIMIT"


# ==========================================================================
# 4. Adapter Registry Tests
# ==========================================================================

def test_registry_supported_platforms():
    """Registry returns all three supported platforms."""
    registry = PublishingAdapterRegistry()
    supported = registry.get_supported_platforms()
    assert "youtube_shorts" in supported
    assert "instagram_reels" in supported
    assert "tiktok" in supported


def test_registry_selects_mock_adapters():
    """Registry successfully returns mock adapter instances for supported platforms."""
    yt_adapter = adapter_registry.get_adapter(PublishingPlatform.YOUTUBE_SHORTS)
    assert isinstance(yt_adapter, YouTubeMockAdapter)

    ig_adapter = adapter_registry.get_adapter("instagram_reels")
    assert isinstance(ig_adapter, InstagramMockAdapter)

    tt_adapter = adapter_registry.get_adapter(PublishingPlatform.TIKTOK)
    assert isinstance(tt_adapter, TikTokMockAdapter)


def test_registry_rejects_unsupported_platform():
    """Requesting an unsupported platform raises ValueError."""
    registry = PublishingAdapterRegistry()
    with pytest.raises(ValueError) as exc_info:
        registry.get_adapter("twitter_x")
    assert "Unsupported publishing platform" in str(exc_info.value)


def test_registry_safely_rejects_live_mode_when_mock_disabled():
    """
    CRITICAL: When PUBLISHING_MOCK_MODE=False, requesting an adapter raises NotImplementedError.
    Never silently falls back to mock.
    """
    with patch("backend.config.settings.PUBLISHING_MOCK_MODE", False):
        registry = PublishingAdapterRegistry()
        with pytest.raises(NotImplementedError) as exc_info:
            registry.get_adapter("youtube_shorts")
        assert "Live publishing adapter for 'youtube_shorts' is not implemented yet" in str(exc_info.value)
        assert "PUBLISHING_MOCK_MODE=True" in str(exc_info.value)

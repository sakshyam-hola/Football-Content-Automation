"""
FootyFlow AI - Publishing Platform Adapters Package (Phase 8 – Stage 2)
"""

from backend.services.publishing_adapters.base import (
    BasePublishingAdapter,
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

__all__ = [
    "BasePublishingAdapter",
    "AdapterPublishRequest",
    "AdapterPublishResponse",
    "AdapterStatusResponse",
    "YouTubeMockAdapter",
    "InstagramMockAdapter",
    "TikTokMockAdapter",
    "PublishingAdapterRegistry",
    "adapter_registry",
]

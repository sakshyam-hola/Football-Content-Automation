"""
FootyFlow AI - Publishing Adapter Registry & Factory (Phase 8 – Stage 2)
Central registry responsible for selecting and instantiating social media adapters.

Rules:
1. Registers YouTube Shorts, Instagram Reels, and TikTok mock adapters.
2. Rejects unsupported platforms with ValueError.
3. Strictly respects PUBLISHING_MOCK_MODE:
   - If PUBLISHING_MOCK_MODE is False (live mode requested), raises NotImplementedError.
   - Never silently falls back from live to mock.
"""

from typing import Dict, Type, Union, List
from backend.config import settings
from backend.models.publishing import PublishingPlatform
from backend.services.publishing_adapters.base import BasePublishingAdapter
from backend.services.publishing_adapters.youtube_mock import YouTubeMockAdapter
from backend.services.publishing_adapters.instagram_mock import InstagramMockAdapter
from backend.services.publishing_adapters.tiktok_mock import TikTokMockAdapter


class PublishingAdapterRegistry:
    """
    Registry and factory for social publishing adapters.
    Guarantees strict isolation between mock mode and future live implementations.
    """

    def __init__(self):
        self._mock_adapters: Dict[str, Type[BasePublishingAdapter]] = {
            PublishingPlatform.YOUTUBE_SHORTS.value: YouTubeMockAdapter,
            PublishingPlatform.INSTAGRAM_REELS.value: InstagramMockAdapter,
            PublishingPlatform.TIKTOK.value: TikTokMockAdapter,
        }
        # Live adapters registry placeholder (empty until live adapters are built)
        self._live_adapters: Dict[str, Type[BasePublishingAdapter]] = {}

    def get_supported_platforms(self) -> List[str]:
        """Returns list of supported platform identifiers."""
        return list(self._mock_adapters.keys())

    def get_adapter(
        self,
        platform: Union[PublishingPlatform, str],
        force_mock: bool = False,
    ) -> BasePublishingAdapter:
        """
        Factory method returning an adapter instance for the specified platform.

        Args:
            platform: Platform name or enum (e.g. 'youtube_shorts', 'tiktok')
            force_mock: If True, forces return of mock adapter regardless of config.

        Raises:
            ValueError: If platform is unsupported.
            NotImplementedError: If PUBLISHING_MOCK_MODE is False and live adapter is not yet implemented.
        """
        # Normalize platform string
        platform_key = platform.value if isinstance(platform, PublishingPlatform) else str(platform).lower().strip()

        if platform_key not in self._mock_adapters:
            supported = ", ".join(self.get_supported_platforms())
            raise ValueError(
                f"Unsupported publishing platform: '{platform_key}'. Supported platforms: [{supported}]."
            )

        # Check mock mode configuration
        is_mock_mode = force_mock or getattr(settings, "PUBLISHING_MOCK_MODE", True)

        if not is_mock_mode:
            # Live publishing requested
            live_cls = self._live_adapters.get(platform_key)
            if not live_cls:
                raise NotImplementedError(
                    f"Live publishing adapter for '{platform_key}' is not implemented yet. "
                    "Live publishing is disabled. Set PUBLISHING_MOCK_MODE=True in environment/config to use mock adapters."
                )
            return live_cls()

        # Instantiate mock adapter
        adapter_cls = self._mock_adapters[platform_key]
        return adapter_cls()


# Default singleton instance
adapter_registry = PublishingAdapterRegistry()

"""
FootyFlow AI - Centralized Official Policy Source Registry
Authoritative official documentation URLs for YouTube, Instagram, and TikTok.
Strictly official platform domains only — no third-party blogs or unverified summaries.
"""
from typing import List, Dict, Any

OFFICIAL_POLICY_SOURCES: List[Dict[str, Any]] = [
    # ----------------------------------------------------
    # YouTube Official Policy Sources
    # ----------------------------------------------------
    {
        "platform": "youtube",
        "category": "monetization",
        "name": "YouTube Partner Program Overview & Eligibility",
        "url": "https://support.google.com/youtube/answer/1311392",
        "description": "Official criteria, watch hours, subscriber limits, and Shorts monetization thresholds for the YouTube Partner Program (YPP)."
    },
    {
        "platform": "youtube",
        "category": "reused_content",
        "name": "YouTube Reused & Repetitious Content Policy",
        "url": "https://support.google.com/youtube/answer/6162278",
        "description": "Defines what content can be monetized. Crucial rules regarding commentary, narrative additions, transformative value, and mass-produced repetition."
    },
    {
        "platform": "youtube",
        "category": "copyright_fair_use",
        "name": "YouTube Copyright & Fair Use Guidelines",
        "url": "https://support.google.com/youtube/answer/2801973",
        "description": "Rules on copyright exceptions, fair use four-factor doctrine, and handling licensed sports broadcasts in video critiques."
    },
    {
        "platform": "youtube",
        "category": "synthetic_ai",
        "name": "YouTube Altered or Synthetic Content Disclosure",
        "url": "https://support.google.com/youtube/answer/14328491",
        "description": "Mandatory disclosure rules for AI-generated voices, realistic manipulated media, and synthetic avatar likenesses."
    },

    # ----------------------------------------------------
    # Instagram / Meta Official Policy Sources
    # ----------------------------------------------------
    {
        "platform": "instagram",
        "category": "monetization",
        "name": "Meta Content Monetization Policies",
        "url": "https://transparency.meta.com/policies/monetization-content/",
        "description": "Specific guidelines on prohibited formats (static images with audio, looping videos), unoriginal content, and engagement bait on Reels."
    },
    {
        "platform": "instagram",
        "category": "monetization_partner",
        "name": "Meta Partner Monetization Policies",
        "url": "https://transparency.meta.com/policies/partner-monetization-policies/",
        "description": "Eligibility rules for creators, authentic presence verification, and intellectual property compliance on Instagram and Facebook."
    },
    {
        "platform": "instagram",
        "category": "community_standards",
        "name": "Meta Community Standards",
        "url": "https://transparency.meta.com/policies/community-standards/",
        "description": "Global baseline policies on authentic identity, spam prevention, copyright enforcement, and recommendation algorithm eligibility."
    },

    # ----------------------------------------------------
    # TikTok Official Policy Sources
    # ----------------------------------------------------
    {
        "platform": "tiktok",
        "category": "creator_rewards",
        "name": "TikTok Creator Rewards Program Guidelines",
        "url": "https://support.tiktok.com/en/business-and-creator/creator-rewards-program",
        "description": "Monetization reward requirements (originality criteria, minimum 1-minute high-quality duration, search value factor, audience engagement)."
    },
    {
        "platform": "tiktok",
        "category": "community_guidelines",
        "name": "TikTok Community Guidelines",
        "url": "https://www.tiktok.com/community-guidelines/",
        "description": "Platform-wide rules on intellectual property, synthetic media labels (AIGC label requirement), integrity, and For You Page recommendation eligibility."
    },
    {
        "platform": "tiktok",
        "category": "copyright",
        "name": "TikTok Global Copyright Policy",
        "url": "https://www.tiktok.com/legal/page/global/copyright-policy/en",
        "description": "Copyright infringement detection, DMCA notice processes, repeat infringer strikes, and rules for sports clip reuse."
    }
]


def get_official_sources_for_platform(platform: str) -> List[Dict[str, Any]]:
    """Filters registered sources by platform name."""
    plat = platform.lower()
    return [s for s in OFFICIAL_POLICY_SOURCES if s["platform"] == plat]

"""
FootyFlow AI - Original Video Angle Generator
Generates multiple creative vertical angles for YouTube Shorts, Reels, and TikTok.
Uses Ollama local LLM when online, with an automated heuristic template fallback.
"""
import json
import logging
from typing import Dict, Any, List
import httpx

from backend.config import settings
from backend.services.ollama_service import ollama_service

logger = logging.getLogger("FootyFlow.AngleGenerator")


class VideoAngleGenerator:
    """
    Synthesizes diverse, high-retention vertical video concepts from a verified research topic.
    """

    async def generate_angles(
        self,
        title: str,
        category: str,
        primary_entity: str,
        summary: str,
        is_rumour: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Attempts Ollama LLM generation. Falls back to deterministic heuristic angle generation
        if Ollama is offline or unavailable.
        """
        ollama_status = await ollama_service.check_status()

        if ollama_status.get("available") and ollama_status.get("status") == "online":
            try:
                ai_angles = await self._generate_via_ollama(
                    title=title,
                    category=category,
                    primary_entity=primary_entity,
                    summary=summary,
                    is_rumour=is_rumour
                )
                if ai_angles and len(ai_angles) >= 2:
                    return ai_angles
            except Exception as exc:
                logger.warning("Ollama angle generation failed (%s). Using heuristic angle engine.", exc)

        # Fallback to structured heuristic angles
        return self._generate_heuristic_angles(
            title=title,
            category=category,
            primary_entity=primary_entity,
            summary=summary,
            is_rumour=is_rumour
        )

    async def _generate_via_ollama(
        self,
        title: str,
        category: str,
        primary_entity: str,
        summary: str,
        is_rumour: bool
    ) -> List[Dict[str, Any]]:
        """
        Generates original short-form angles using local Ollama model.
        """
        context = "NOTE: This story is an unconfirmed TRANSFER RUMOUR. Frame it as speculative discussion, not a completed fact." if is_rumour else "Frame it as verified matchday/career analysis."

        prompt = f"""You are a senior football content creator specializing in viral 9:16 vertical videos (YouTube Shorts, TikTok, Instagram Reels).
Football Topic: "{title}"
Primary Subject: {primary_entity}
Category: {category}
Summary: {summary}
{context}

Generate exactly 3 original, high-retention video angles. Each must take a different storytelling perspective.
Return ONLY a valid JSON list matching this schema:
[
  {{
    "angle_title": "Short punchy title of this angle",
    "hook_concept": "The exact 3-second visual and spoken hook line to open the video",
    "target_platform": "YouTube Shorts / TikTok",
    "retention_strategy": "Why viewers will watch until the last second (e.g. curiosity gap, controversy debate, unexpected stat)"
  }}
]
"""
        payload = {
            "model": settings.OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "format": "json"
        }

        async with httpx.AsyncClient(timeout=25.0) as client:
            res = await client.post(f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/generate", json=payload)
            if res.status_code == 200:
                raw_response = res.json().get("response", "")
                parsed = json.loads(raw_response)
                if isinstance(parsed, dict) and "angles" in parsed:
                    parsed = parsed["angles"]
                if isinstance(parsed, list):
                    angles = []
                    for item in parsed:
                        if "angle_title" in item and "hook_concept" in item:
                            angles.append({
                                "angle_title": str(item["angle_title"]).strip(),
                                "hook_concept": str(item["hook_concept"]).strip(),
                                "target_platform": str(item.get("target_platform", "YouTube Shorts / TikTok")),
                                "retention_strategy": str(item.get("retention_strategy", "Curiosity Loop"))
                            })
                    return angles

        return []

    def _generate_heuristic_angles(
        self,
        title: str,
        category: str,
        primary_entity: str,
        summary: str,
        is_rumour: bool
    ) -> List[Dict[str, Any]]:
        """
        Deterministic, high-quality angle generation templates tailored for vertical sports media.
        """
        entity = primary_entity if primary_entity != "Football World" else "this manager"

        if is_rumour:
            return [
                {
                    "angle_title": f"The Real Financial & Tactical Truth Behind {entity}",
                    "hook_concept": f"Nobody is asking the real question about the latest {entity} rumors...",
                    "target_platform": "TikTok / YouTube Shorts",
                    "retention_strategy": "Debunks speculation and explains squad fit or wage bill realities."
                },
                {
                    "angle_title": "Why Rival Fans Are Panicking Over This Move",
                    "hook_concept": f"If this rumor actually happens, here is why rival defenses are in serious trouble.",
                    "target_platform": "Instagram Reels",
                    "retention_strategy": "Hype and rivalry tension with tactical lineup simulation."
                },
                {
                    "angle_title": "Masterclass or Catastrophe: The Fan Debate",
                    "hook_concept": f"Is signing {entity} pure genius or a complete disaster waiting to happen?",
                    "target_platform": "YouTube Shorts",
                    "retention_strategy": "Binary debate closing with a call-to-action for comments."
                }
            ]

        if "tactics" in category.lower() or "tactical" in title.lower():
            return [
                {
                    "angle_title": f"The Secret Tactical Shift With {entity}",
                    "hook_concept": f"Watch closely at what {entity} did off the ball right here...",
                    "target_platform": "YouTube Shorts / TikTok",
                    "retention_strategy": "Telestration breakdown of movement that viewers missed live."
                },
                {
                    "angle_title": "How One Formation Tweak Decided Everything",
                    "hook_concept": "Everyone blamed the striker, but the match was actually lost in the 23rd minute.",
                    "target_platform": "Instagram Reels",
                    "retention_strategy": "Subverts common fan consensus with statistical backing."
                },
                {
                    "angle_title": "The Blueprint to Stopping This System",
                    "hook_concept": f"How do you stop {entity}? One manager just cracked the code.",
                    "target_platform": "YouTube Shorts",
                    "retention_strategy": "Step-by-step counter-strategy walkthrough."
                }
            ]

        # Standard Storytelling & Journey Angles
        return [
            {
                "angle_title": f"The Turning Point in {entity}'s Season",
                "hook_concept": f"Six months ago, everyone wrote off {entity}. Today, nobody can stop him.",
                "target_platform": "YouTube Shorts / TikTok",
                "retention_strategy": "Emotional redemption arc with dramatic before/after contrast."
            },
            {
                "angle_title": "The Overlooked Stat Nobody Is Talking About",
                "hook_concept": f"Look at this number from {entity}. It hasn't happened in European football in 12 years.",
                "target_platform": "TikTok",
                "retention_strategy": "Statistical shock value held until 10 seconds in."
            },
            {
                "angle_title": "What This Means For The Trophy Race",
                "hook_concept": f"Did {entity} just hand the title race to their biggest rivals?",
                "target_platform": "Instagram Reels",
                "retention_strategy": "High-stakes title race implications and fan debate."
            }
        ]


angle_generator = VideoAngleGenerator()

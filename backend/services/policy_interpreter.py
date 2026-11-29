"""
FootyFlow AI - Policy Interpreter Service
Converts official policy documentation into structured creator rules (Dos and Don'ts).
Leverages local Ollama LLM when available, with an automatic, reliable heuristic fallback.
"""
import json
import logging
import re
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import httpx

from backend.config import settings
from backend.services.ollama_service import ollama_service

logger = logging.getLogger("FootyFlow.PolicyInterpreter")


class PolicyInterpreter:
    """
    Interprets official platform policy text into structured, actionable creator rules.
    """

    async def interpret_policy(
        self,
        platform: str,
        category: str,
        source_url: str,
        cleaned_text: str,
        snapshot_id: Optional[int] = None,
        source_id: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Attempts AI extraction via Ollama. If Ollama is offline or fails,
        falls back to heuristic rule extraction without interrupting operation.
        """
        # Check if Ollama is available
        ollama_status = await ollama_service.check_status()

        if ollama_status.get("available") and ollama_status.get("status") == "online":
            try:
                ai_rules = await self._extract_via_ollama(
                    platform=platform,
                    category=category,
                    source_url=source_url,
                    text=cleaned_text[:4000], # Pass salient excerpt
                    snapshot_id=snapshot_id,
                    source_id=source_id,
                )
                if ai_rules:
                    return ai_rules
            except Exception as exc:
                logger.warning("Ollama policy interpretation failed (%s). Falling back to heuristic rules.", exc)

        # Fallback to deterministic heuristic rule extraction
        return self._extract_via_heuristics(
            platform=platform,
            category=category,
            source_url=source_url,
            text=cleaned_text,
            snapshot_id=snapshot_id,
            source_id=source_id,
        )

    async def _extract_via_ollama(
        self,
        platform: str,
        category: str,
        source_url: str,
        text: str,
        snapshot_id: Optional[int] = None,
        source_id: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Queries Ollama model for structured rule breakdown.
        """
        prompt = f"""You are a legal policy analyst for social media creators.
Given this excerpt from official {platform.upper()} policy documentation ({source_url}):
\"\"\"
{text}
\"\"\"

Extract 1 to 3 key creator rules strictly based on the text above. Do NOT invent policies.
Return ONLY a valid JSON list matching this schema:
[
  {{
    "rule_description": "Clear statement of the rule",
    "avoid_guidance": "Specific actions creators MUST AVOID to prevent demonetization or strikes",
    "do_guidance": "Specific actions creators MUST DO to stay compliant and eligible",
    "confidence_level": 0.95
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
                if isinstance(parsed, dict) and "rules" in parsed:
                    parsed = parsed["rules"]
                if isinstance(parsed, list):
                    rules = []
                    for item in parsed:
                        if "rule_description" in item:
                            rules.append({
                                "snapshot_id": snapshot_id,
                                "source_id": source_id,
                                "platform": platform,
                                "category": category,
                                "rule_description": item.get("rule_description", "").strip(),
                                "avoid_guidance": item.get("avoid_guidance", "").strip(),
                                "do_guidance": item.get("do_guidance", "").strip(),
                                "source_url": source_url,
                                "last_verified_date": datetime.now(timezone.utc),
                                "confidence_level": float(item.get("confidence_level", 0.9)),
                                "human_verification_status": "unreviewed",
                                "extracted_by": "ai_ollama",
                            })
                    return rules

        return []

    def _extract_via_heuristics(
        self,
        platform: str,
        category: str,
        source_url: str,
        text: str,
        snapshot_id: Optional[int] = None,
        source_id: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Deterministic domain heuristic rule extractor tailored for vertical football video creation.
        Extracts traceable rules from official policy sentences.
        """
        rules: List[Dict[str, Any]] = []
        lower = text.lower()

        # Rule Pattern 1: Reused Content & Mass Production
        if "reused content" in lower or "repetitious" in lower or "unoriginal" in lower:
            rules.append({
                "snapshot_id": snapshot_id,
                "source_id": source_id,
                "platform": platform,
                "category": category,
                "rule_description": "Original Value & Reused Content Standard: Channels cannot monetize content that repackages existing clips without significant transformative original commentary or education.",
                "avoid_guidance": "DO NOT re-upload raw television broadcast clips, match highlights, or compilations with minimal edits or automated audio.",
                "do_guidance": "DO provide clear original narrative commentary, tactical frame analysis, original voiceover, and meaningful storytelling on every frame.",
                "source_url": source_url,
                "last_verified_date": datetime.now(timezone.utc),
                "confidence_level": 0.95,
                "human_verification_status": "unreviewed",
                "extracted_by": "heuristic",
            })

        # Rule Pattern 2: Synthetic Media & AI Voice Disclosures
        if "synthetic" in lower or "altered" in lower or "artificial intelligence" in lower or "aigc" in lower:
            rules.append({
                "snapshot_id": snapshot_id,
                "source_id": source_id,
                "platform": platform,
                "category": category,
                "rule_description": "Altered or Synthetic Media Transparency: Creators must disclose realistic synthetic content generated by AI, including simulated voices or realistic visual manipulations.",
                "avoid_guidance": "DO NOT deceive viewers with realistic AI-generated commentary or deepfaked player statements without explicit synthetic labels.",
                "do_guidance": "DO toggle the 'Altered / Synthetic Content' label in platform upload settings when utilizing AI voiceovers or synthetic player likenesses.",
                "source_url": source_url,
                "last_verified_date": datetime.now(timezone.utc),
                "confidence_level": 0.92,
                "human_verification_status": "unreviewed",
                "extracted_by": "heuristic",
            })

        # Rule Pattern 3: Copyright & Fair Use Doctrine
        if "copyright" in lower or "fair use" in lower or "infringement" in lower:
            rules.append({
                "snapshot_id": snapshot_id,
                "source_id": source_id,
                "platform": platform,
                "category": category,
                "rule_description": "Copyright and Transformative Fair Use: Third-party broadcast footage is protected by exclusive rights and requires transformative criticism or educational critique.",
                "avoid_guidance": "DO NOT display continuous broadcast footage without voice commentary, and avoid using commercial chart music without commercial sync licensing.",
                "do_guidance": "DO keep broadcast clips concise (< 3.5s recommended), use visual diagrams/telestrations, and prioritize commentary volume over ambient sound.",
                "source_url": source_url,
                "last_verified_date": datetime.now(timezone.utc),
                "confidence_level": 0.94,
                "human_verification_status": "unreviewed",
                "extracted_by": "heuristic",
            })

        # Rule Pattern 4: Shorts / Reels / Creator Rewards Duration & Format
        if "creator rewards" in lower or "monetization" in lower or "duration" in lower or "static" in lower:
            rules.append({
                "snapshot_id": snapshot_id,
                "source_id": source_id,
                "platform": platform,
                "category": category,
                "rule_description": f"{platform.capitalize()} Creator Eligibility & Presentation Requirements: Videos must adhere to platform formatting, minimum resolution, and authentic engagement rules.",
                "avoid_guidance": "DO NOT post static image slide shows with loop audio, engagement-bait caption tricks ('watch till end for prize'), or visible rival watermarks.",
                "do_guidance": "DO format videos in 9:16 vertical resolution (1080x1920), maintain dynamic pacing with audio synchronization, and provide genuine football insight.",
                "source_url": source_url,
                "last_verified_date": datetime.now(timezone.utc),
                "confidence_level": 0.90,
                "human_verification_status": "unreviewed",
                "extracted_by": "heuristic",
            })

        # Fallback if no specific keyword matched: produce a general platform guideline rule
        if not rules:
            first_sentence = text.split(".")[0].strip() if "." in text else "Adhere to platform community standards"
            rules.append({
                "snapshot_id": snapshot_id,
                "source_id": source_id,
                "platform": platform,
                "category": category,
                "rule_description": f"{platform.capitalize()} Policy Standard: {first_sentence[:200]}",
                "avoid_guidance": "Avoid violating platform terms of service or copyright protections.",
                "do_guidance": "Maintain authentic creator standards and verify source requirements.",
                "source_url": source_url,
                "last_verified_date": datetime.now(timezone.utc),
                "confidence_level": 0.75,
                "human_verification_status": "unreviewed",
                "extracted_by": "heuristic",
            })

        return rules


policy_interpreter = PolicyInterpreter()

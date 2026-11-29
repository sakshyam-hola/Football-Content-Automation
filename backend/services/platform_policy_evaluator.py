"""
FootyFlow AI - Platform Policy Evaluator Service (Phase 7 – Stage 2)
Integrates Phase 2 Policy Intelligence (PolicySource, PolicySnapshot, PolicyRule)
to evaluate football video projects separately for YouTube, Instagram, and TikTok.

Ensures policy source references, snapshot freshness, and rule evaluations are strictly
isolated by platform without duplicating policy registry or crawler mechanisms.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session

from backend.models.video import VideoProject, VisualAsset, StoryboardScene
from backend.models.audio import AudioAsset
from backend.models.script import Script
from backend.models.policy import PolicySource, PolicySnapshot, PolicyRule
from backend.models.monetization import FindingSeverity


class PlatformPolicyEvaluator:
    """
    Evaluates video projects against official platform monetization & safety rules.
    """

    PLATFORMS = ["youtube", "instagram", "tiktok"]

    def evaluate_platform(
        self,
        session: Session,
        project: VideoProject,
        platform: str
    ) -> List[Dict[str, Any]]:
        """
        Evaluates a video project against active policy rules and freshness for a specific platform.
        """
        plat = platform.lower().strip()
        findings: List[Dict[str, Any]] = []

        # -------------------------------------------------------------
        # 1. Policy Source Availability & Freshness Screening
        # -------------------------------------------------------------
        sources = (
            session.query(PolicySource)
            .filter(PolicySource.platform == plat, PolicySource.is_active == 1)
            .all()
        )

        if not sources:
            # Crucial requirement: Never silently assume missing policy means compliance!
            findings.append({
                "severity": FindingSeverity.MEDIUM.value,
                "description": f"No active policy sources registered for {plat.capitalize()}. Policy intelligence is unverified for this platform.",
                "category": "platform_policy",
                "location": f"policy_{plat}",
                "policy_source_id": None,
                "recommendation": f"Run Policy Intelligence crawler to seed and fetch official {plat.capitalize()} policies."
            })
        else:
            now = datetime.now(timezone.utc)
            stale_sources = []
            for s in sources:
                # Check crawl recency
                if not s.last_crawled_at:
                    stale_sources.append(s)
                else:
                    crawled_at = s.last_crawled_at if s.last_crawled_at.tzinfo else s.last_crawled_at.replace(tzinfo=timezone.utc)
                    if (now - crawled_at) > timedelta(days=30):
                        stale_sources.append(s)

            if stale_sources:
                primary_source = stale_sources[0]
                findings.append({
                    "severity": FindingSeverity.LOW.value,
                    "description": f"Policy documentation for {plat.capitalize()} ({len(stale_sources)} source(s)) is older than 30 days or never crawled. Terms may have updated.",
                    "category": "platform_policy",
                    "location": f"policy_{plat}",
                    "policy_source_id": primary_source.id,
                    "recommendation": "Refresh platform policy snapshots via Policy Intelligence."
                })

        # -------------------------------------------------------------
        # 2. Rule Evaluation
        # -------------------------------------------------------------
        active_rules = (
            session.query(PolicyRule)
            .filter(PolicyRule.platform == plat, PolicyRule.is_active == 1)
            .all()
        )

        script: Optional[Script] = None
        if project.script_id:
            script = session.get(Script, project.script_id)
        narration = (script.full_narration or "").lower() if script else ""

        audio: Optional[AudioAsset] = None
        if project.audio_asset_id:
            audio = session.get(AudioAsset, project.audio_asset_id)

        # Check each active rule against video attributes
        for rule in active_rules:
            r_cat = (rule.category or "").lower()
            r_desc = (rule.rule_description or "").lower()
            avoid_text = (rule.avoid_guidance or "").lower()

            # Rule check: Reused / Repetitive content
            if "reused" in r_cat or "original" in r_desc:
                if script and (script.word_count or 0) < 30:
                    findings.append({
                        "severity": FindingSeverity.HIGH.value if "strict" in avoid_text or "prohibit" in avoid_text else FindingSeverity.MEDIUM.value,
                        "description": f"{plat.capitalize()} rule ({rule.category or 'Monetization'}): Content must provide meaningful original commentary. Minimal narration may be flagged as reused content.",
                        "category": "platform_policy",
                        "location": "script",
                        "policy_source_id": rule.source_id,
                        "recommendation": "Add in-depth editorial voiceover analysis."
                    })

            # Rule check: Clickbait & Speculation
            if "clickbait" in r_cat or "speculation" in r_desc:
                if script and script.is_rumour and ("confirmed" in narration or "official" in narration):
                    findings.append({
                        "severity": FindingSeverity.HIGH.value,
                        "description": f"{plat.capitalize()} policy violation: Transfer speculation presented as confirmed news in narration.",
                        "category": "platform_policy",
                        "location": "script",
                        "policy_source_id": rule.source_id,
                        "recommendation": "Frame as transfer debate and explicitly state unconfirmed status."
                    })

            # Rule check: Synthetic AI disclosure
            if "synthetic" in r_cat or "ai" in r_cat:
                if audio and audio.narration_method == "ai_generated":
                    findings.append({
                        "severity": FindingSeverity.INFO.value,
                        "description": f"{plat.capitalize()} policy reminder: {rule.rule_description}",
                        "category": "platform_policy",
                        "location": "audio",
                        "policy_source_id": rule.source_id,
                        "recommendation": "Comply with platform AI disclosure guidelines."
                    })

        return findings

    def evaluate_all(self, session: Session, project: VideoProject) -> Dict[str, List[Dict[str, Any]]]:
        """
        Evaluates the video project across all supported platforms.
        Returns a dict mapping platform name -> list of platform-specific findings.
        """
        return {
            platform: self.evaluate_platform(session, project, platform)
            for platform in self.PLATFORMS
        }


platform_policy_evaluator = PlatformPolicyEvaluator()

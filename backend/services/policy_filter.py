"""
FootyFlow AI - Policy Intelligence Filter for Football Research
Cross-checks discovered football topics against verified Policy Intelligence rules.
Flags copyright, asset usage, unoriginality, and synthetic disclosure guidance.
Never rejects legitimate football analysis — flags constructive creator guidance instead.
"""
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from backend.models.policy import PolicyRule


class ResearchPolicyFilter:
    """
    Evaluates football research topics against platform monetization & copyright rules.
    """

    def evaluate_topic_policies(
        self,
        db: Session,
        title: str,
        category: str,
        is_rumour: bool,
        summary: str
    ) -> List[Dict[str, Any]]:
        """
        Retrieves active rules from the Policy Intelligence module and generates
        actionable safety precautions for production.
        """
        flags: List[Dict[str, Any]] = []
        combined_text = f"{title} {category} {summary}".lower()

        # Query active rules from SQLite
        rules = db.query(PolicyRule).filter(PolicyRule.is_active == 1).all()

        # Check 1: Copyrighted Match Broadcast Footage (Premier League, UCL, La Liga)
        has_match_action = any(k in combined_text for k in ["goal", "match", "vs", "tackle", "assist", "highlights", "win", "defeat", "derby", "final"])
        if has_match_action:
            flags.append({
                "category": "copyright_fair_use",
                "severity": "caution",
                "title": "Broadcast Rights & Fair Use Precaution",
                "notice": "Match action discussed. Do NOT use uninterrupted TV broadcast footage (> 3.5s).",
                "guidance": "Incorporate tactical pitch telestrations, player stat radar overlays, and continuous original voiceover commentary."
            })

        # Check 2: Speculation & Misleading Claims (Transfer Rumours)
        if is_rumour or "transfer" in category.lower() or "rumour" in combined_text:
            flags.append({
                "category": "clickbait_integrity",
                "severity": "advisory",
                "title": "Speculation Transparency Standard",
                "notice": "Story contains unconfirmed transfer speculation.",
                "guidance": "Frame the video as transfer debate/analysis. Do NOT use misleading definitive headlines like '[Player] Confirmed Signed' without official club verification."
            })

        # Check 3: Reused Content & Mass-Production Rule
        if "reused_content" in [r.category for r in rules] or any(k in combined_text for k in ["top 10", "compilation", "all goals", "moments"]):
            flags.append({
                "category": "reused_content",
                "severity": "advisory",
                "title": "Original Transformative Narrative Required",
                "notice": "Shorts algorithm penalizes repetitious or unoriginal highlight compilations.",
                "guidance": "Maintain a singular compelling storytelling arc with an analytical perspective."
            })

        # Check 4: AI Voiceover / Synthetic Likeness Disclosure Reminder
        flags.append({
            "category": "synthetic_ai",
            "severity": "info",
            "title": "AI Narration Disclosure Notice",
            "notice": "If producing this video with AI-synthesized commentary, toggle the platform 'Altered or Synthetic Content' disclosure.",
            "guidance": "Ensures full compliance with YouTube and TikTok GenAI transparency policies."
        })

        return flags


research_policy_filter = ResearchPolicyFilter()

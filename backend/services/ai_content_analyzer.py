"""
FootyFlow AI - AI Content & Synthetic Media Analyzer Service (Phase 7 – Stage 2)
Evaluates AI-generated content, synthetic voice synthesis, altered media, and platform-specific
disclosure obligations across YouTube Shorts, Instagram Reels, and TikTok.

Reuses Phase 2 Policy Intelligence rules for 'synthetic_ai'.
"""

from typing import List, Dict, Any, Optional
import re
from sqlalchemy.orm import Session

from backend.models.video import VideoProject, VisualAsset, StoryboardScene
from backend.models.audio import AudioAsset
from backend.models.script import Script
from backend.models.policy import PolicyRule
from backend.models.monetization import FindingSeverity


class AIContentAnalyzer:
    """
    Evaluates AI-generated media components and platform disclosure compliance.
    """

    def analyze(self, session: Session, project: VideoProject) -> Dict[str, Any]:
        """
        Evaluates project for synthetic voice, AI visuals, and required platform disclosures.
        Returns:
          - has_ai_content: bool
          - ai_components: dict of detected AI elements
          - required_disclosures: dict by platform
          - findings: list of structured findings
        """
        findings: List[Dict[str, Any]] = []
        ai_components: Dict[str, Any] = {
            "has_ai_voice": False,
            "voice_engine": None,
            "has_synthetic_visuals": False,
            "synthetic_scene_count": 0,
            "photorealistic_real_person_risk": False
        }

        # Query active Phase 2 synthetic media policy rules
        ai_policy_rules = session.query(PolicyRule).filter(
            PolicyRule.category == "synthetic_ai",
            PolicyRule.is_active == 1
        ).all()

        # -------------------------------------------------------------
        # 1. AI Voice Narration Evaluation
        # -------------------------------------------------------------
        audio: Optional[AudioAsset] = None
        if project.audio_asset_id:
            audio = session.get(AudioAsset, project.audio_asset_id)

        if audio and audio.narration_method == "ai_generated":
            ai_components["has_ai_voice"] = True
            ai_components["voice_engine"] = audio.voice_engine
            findings.append({
                "severity": FindingSeverity.INFO.value,
                "description": f"AI voice synthesis detected (engine: {audio.voice_engine or 'edge-tts'}).",
                "category": "synthetic_ai",
                "location": "audio",
                "audio_asset_id": audio.id,
                "recommendation": "Toggle platform AI-generated content label during upload."
            })

        # -------------------------------------------------------------
        # 2. AI Graphics & Synthetic Visuals Evaluation
        # -------------------------------------------------------------
        scenes = (
            session.query(StoryboardScene)
            .filter_by(project_id=project.id)
            .order_by(StoryboardScene.scene_order)
            .all()
        )

        synthetic_count = 0
        for scene in scenes:
            if scene.asset_id:
                visual = session.get(VisualAsset, scene.asset_id)
                if visual and visual.source_type == "synthetic_generated":
                    synthetic_count += 1
            elif scene.generated_asset_path:
                synthetic_count += 1

        if synthetic_count > 0:
            ai_components["has_synthetic_visuals"] = True
            ai_components["synthetic_scene_count"] = synthetic_count
            findings.append({
                "severity": FindingSeverity.INFO.value,
                "description": f"Video contains {synthetic_count} synthetic graphics cards / diagrams. Graphical infographics are permitted across all platforms.",
                "category": "synthetic_ai",
                "location": "scenes",
                "recommendation": None
            })

        # -------------------------------------------------------------
        # 3. Misleading Representation / Deepfake Likeness Check
        # -------------------------------------------------------------
        script: Optional[Script] = None
        if project.script_id:
            script = session.get(Script, project.script_id)

        narration_text = (script.full_narration or "").lower() if script else ""

        # Check for realistic depiction claims or synthetic quotes attributed to real players
        synthetic_quotes_detected = bool(re.search(r'\b(said to me|in my interview with him|he personally told us)\b', narration_text))
        if synthetic_quotes_detected and ai_components["has_ai_voice"]:
            ai_components["photorealistic_real_person_risk"] = True
            findings.append({
                "severity": FindingSeverity.HIGH.value,
                "description": "Script narration claims personal statements from real footballers combined with synthetic narration. Fabricated direct quotes trigger platform deceptive media violations.",
                "category": "synthetic_ai",
                "location": "script",
                "script_id": script.id if script else None,
                "recommendation": "Clarify that quotes are cited from public press conferences or verified public statements."
            })

        # -------------------------------------------------------------
        # 4. Platform-Specific Disclosure Obligations
        # -------------------------------------------------------------
        has_ai = ai_components["has_ai_voice"] or ai_components["has_synthetic_visuals"]
        required_disclosures: Dict[str, Dict[str, Any]] = {
            "youtube": {
                "label_required": ai_components["has_ai_voice"] or ai_components["photorealistic_real_person_risk"],
                "label_name": "Altered or synthetic content",
                "reason": "YouTube requires creator self-disclosure when realistic sound or visuals are created or modified digitally."
            },
            "tiktok": {
                "label_required": has_ai,
                "label_name": "AI-generated content (AIGC toggle)",
                "reason": "TikTok Community Guidelines mandate the AI-generated content toggle for all AI-synthesized audio or realistic visual media."
            },
            "instagram": {
                "label_required": ai_components["has_ai_voice"] or ai_components["photorealistic_real_person_risk"],
                "label_name": "Made with AI",
                "reason": "Meta policy requires 'Made with AI' label for photorealistic AI imagery or digitally altered audio depicting real individuals."
            }
        }

        # Add actionable disclosure findings for platforms requiring notices
        for plat, disc in required_disclosures.items():
            if disc["label_required"]:
                findings.append({
                    "severity": FindingSeverity.INFO.value,
                    "description": f"{plat.capitalize()} disclosure required: '{disc['label_name']}'. {disc['reason']}",
                    "category": "synthetic_ai",
                    "location": f"platform_{plat}",
                    "recommendation": f"Enable the '{disc['label_name']}' toggle in the {plat.capitalize()} upload settings."
                })

        return {
            "has_ai_content": has_ai,
            "ai_components": ai_components,
            "required_disclosures": required_disclosures,
            "findings": findings
        }


ai_content_analyzer = AIContentAnalyzer()

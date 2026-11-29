"""
FootyFlow AI - Copyright Risk Analyzer Service (Phase 7 – Stage 2)
Evaluates copyright, licensing, and broadcast rights risks for football short-form videos.
Screens visual assets, audio tracks, broadcast footage markers, missing attributions,
and unverified third-party media.

LEGAL NOTICE: This automated screening evaluates provenance and licensing metadata.
It does NOT constitute formal legal advice, nor does it guarantee protection against
copyright strikes, content ID claims, or takedown notices under the DMCA or local laws.
Transformative use or fair use cannot be definitively determined by software.
"""

from typing import List, Dict, Any, Optional
import re
from sqlalchemy.orm import Session

from backend.models.video import VideoProject, VisualAsset, StoryboardScene
from backend.models.audio import AudioAsset
from backend.models.monetization import FindingSeverity

# Indicators of copyrighted football broadcast footage (strictly restricted by leagues)
BROADCAST_FOOTAGE_PATTERNS = [
    r"\bbroadcast\b",
    r"\btv footage\b",
    r"\bmatch stream\b",
    r"\bmatch clip(s)?\b",
    r"\bmatch footage\b",
    r"\btv broadcast\b",
    r"\bsky sports\b",
    r"\btnt sports\b",
    r"\bpremier league broadcast\b",
    r"\bchampions league footage\b",
    r"\bbein sports\b",
    r"\bpeacock stream\b",
    r"\bdazn footage\b",
    r"\bcanal\+\b",
    r"\bmovistar\b",
    r"\boptus sport\b",
]

# Recognised verified licenses in FootyFlow
SAFE_LICENSES = [
    "original_generated",
    "creator_owned",
    "commercial_licensed",
    "public_domain",
]


class CopyrightRiskAnalyzer:
    """
    Evaluates copyright risks across visual assets, narration, and background media.
    """

    def analyze(self, session: Session, project: VideoProject) -> Dict[str, Any]:
        """
        Analyzes copyright risks across all project assets and scenes.
        Returns:
          - has_high_copyright_risk: bool
          - findings: list of structured finding dicts
        """
        findings: List[Dict[str, Any]] = []
        has_critical = False
        has_high = False

        # -------------------------------------------------------------
        # 1. Visual Assets Licensing & Provenance Screening
        # -------------------------------------------------------------
        scenes = (
            session.query(StoryboardScene)
            .filter_by(project_id=project.id)
            .order_by(StoryboardScene.scene_order)
            .all()
        )

        for scene in scenes:
            scene_loc = f"scene_{scene.scene_order}"
            visual: Optional[VisualAsset] = None
            if scene.asset_id:
                visual = session.get(VisualAsset, scene.asset_id)

            # Check scene narration and visual description for broadcast footage keywords
            combined_desc = f"{scene.narration_text or ''} {scene.visual_description or ''}".lower()
            broadcast_match = any(re.search(pat, combined_desc) for pat in BROADCAST_FOOTAGE_PATTERNS)

            if broadcast_match:
                has_critical = True
                findings.append({
                    "severity": FindingSeverity.CRITICAL.value,
                    "description": f"Broadcast match footage detected in {scene_loc} description. Official league broadcasts (Premier League, UEFA, FIFA) are strictly protected by automated Content ID fingerprinting.",
                    "category": "copyright_fair_use",
                    "location": scene_loc,
                    "visual_asset_id": scene.asset_id,
                    "recommendation": "Replace broadcast TV footage with synthetic 2D tactical pitch diagrams, player radar stat cards, or licensed photographic stills."
                })

            if not visual:
                if not scene.generated_asset_path:
                    has_high = True
                    findings.append({
                        "severity": FindingSeverity.HIGH.value,
                        "description": f"Scene {scene_loc} has no assigned visual asset or generated graphic. Missing provenance prevents copyright verification.",
                        "category": "copyright_fair_use",
                        "location": scene_loc,
                        "visual_asset_id": None,
                        "recommendation": "Attach a verified visual asset or generate a graphic card."
                    })
                continue

            # Evaluate visual asset license type
            v_title = visual.title or f"Asset #{visual.id}"
            v_license = visual.license_type or "license_unverified"
            v_source = visual.source_type or "external_documented"
            v_status = visual.verification_status or "license_unverified"

            # Check for unverified verification status
            if v_status == "flagged":
                has_critical = True
                findings.append({
                    "severity": FindingSeverity.CRITICAL.value,
                    "description": f"Visual asset '{v_title}' in {scene_loc} has been flagged for copyright concern in the media library.",
                    "category": "copyright_fair_use",
                    "location": scene_loc,
                    "visual_asset_id": visual.id,
                    "recommendation": "Remove or replace the flagged asset immediately."
                })
            elif v_status != "verified":
                has_high = True
                findings.append({
                    "severity": FindingSeverity.HIGH.value,
                    "description": f"Visual asset '{v_title}' has unverified licensing status ('{v_status}'). Unverified third-party imagery poses copyright strike risks.",
                    "category": "copyright_fair_use",
                    "location": scene_loc,
                    "visual_asset_id": visual.id,
                    "recommendation": "Verify license credentials or replace with synthetic generated graphics."
                })

            # Check license type requirements
            if v_license == "license_unverified":
                has_high = True
                findings.append({
                    "severity": FindingSeverity.HIGH.value,
                    "description": f"Visual asset '{v_title}' has license_type 'license_unverified'.",
                    "category": "copyright_fair_use",
                    "location": scene_loc,
                    "visual_asset_id": visual.id,
                    "recommendation": "Specify verified license type (original_generated, creator_owned, commercial_licensed, or public_domain)."
                })
            elif v_license == "creative_commons_cc_by":
                # CC-BY requires explicit attribution
                if not visual.attribution or not visual.attribution.strip():
                    findings.append({
                        "severity": FindingSeverity.MEDIUM.value,
                        "description": f"Visual asset '{v_title}' is licensed under CC-BY but lacks mandatory creator attribution.",
                        "category": "copyright_fair_use",
                        "location": scene_loc,
                        "visual_asset_id": visual.id,
                        "recommendation": "Add source creator credit to attribution field and on-screen caption."
                    })

            # Check if asset title or tags indicate broadcast footage
            asset_text = f"{v_title} {' '.join(visual.tags or [])}".lower()
            if any(re.search(pat, asset_text) for pat in BROADCAST_FOOTAGE_PATTERNS):
                has_critical = True
                findings.append({
                    "severity": FindingSeverity.CRITICAL.value,
                    "description": f"Visual asset '{v_title}' appears to contain copyrighted football broadcast footage.",
                    "category": "copyright_fair_use",
                    "location": scene_loc,
                    "visual_asset_id": visual.id,
                    "recommendation": "Do not publish broadcast video clips. Replace with original data telestrations."
                })

        # -------------------------------------------------------------
        # 2. Audio Licensing & Background Music Screening
        # -------------------------------------------------------------
        audio: Optional[AudioAsset] = None
        if project.audio_asset_id:
            audio = session.get(AudioAsset, project.audio_asset_id)

        if not audio:
            has_high = True
            findings.append({
                "severity": FindingSeverity.HIGH.value,
                "description": "Project missing narration audio asset. Audio copyright status cannot be evaluated.",
                "category": "copyright_fair_use",
                "location": "audio",
                "recommendation": "Attach validated narration audio asset."
            })
        else:
            if audio.narration_method in ["ai_generated", "own_voice_recording", "own_voice_upload"]:
                findings.append({
                    "severity": FindingSeverity.INFO.value,
                    "description": f"Narration audio method is '{audio.narration_method}'. Original spoken audio poses minimal third-party copyright risk.",
                    "category": "copyright_fair_use",
                    "location": "audio",
                    "audio_asset_id": audio.id,
                    "recommendation": None
                })

        # Check background music settings if configured in project.settings
        settings = project.settings or {}
        bgm_track = settings.get("bgm_track") or settings.get("music_track")
        if bgm_track:
            bgm_license = settings.get("bgm_license", "unverified")
            if bgm_license not in ["royalty_free", "commercial_licensed", "youtube_audio_library"]:
                findings.append({
                    "severity": FindingSeverity.HIGH.value,
                    "description": f"Background music track '{bgm_track}' lacks verified royalty-free or commercial license ('{bgm_license}'). Third-party commercial music triggers automated platform demonetization or muting.",
                    "category": "copyright_fair_use",
                    "location": "audio_bgm",
                    "recommendation": "Use verified royalty-free tracks from platform audio libraries or licensed stock providers."
                })

        return {
            "has_high_copyright_risk": has_critical or has_high,
            "has_critical": has_critical,
            "findings": findings
        }


copyright_risk_analyzer = CopyrightRiskAnalyzer()

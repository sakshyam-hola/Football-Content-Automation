"""
FootyFlow AI - Originality Analyzer Service (Phase 7 – Stage 2)
Evaluates whether a video project contains meaningful original creative contributions,
such as original storytelling, tactical analysis, custom data graphics, and unique narration,
versus low-effort template repetition or minimally modified re-uploads.

DISCLAIMER: Automated originality indicators are heuristic assessments only and do not
guarantee platform monetization clearance or copyright compliance.
"""

from typing import List, Dict, Any, Optional
import re
from sqlalchemy.orm import Session

from backend.models.video import VideoProject, VisualAsset, StoryboardScene
from backend.models.script import Script
from backend.models.audio import AudioAsset
from backend.models.monetization import FindingSeverity

# Keywords that indicate original tactical football commentary & depth
TACTICAL_KEYWORDS = [
    "tactics", "tactical", "formation", "press", "pressing", "counter-press",
    "high line", "low block", "mid block", "expected goals", "xg", "underlap",
    "overlap", "transition", "half-space", "zonal", "man-marking", "possession",
    "build-up", "inverted fullback", "false nine", "double pivot", "box midfield",
    "heat map", "pass map", "progressive carries", "shot creation"
]


class OriginalityAnalyzer:
    """
    Evaluates creative originality and transformation depth of a video project.
    """

    def analyze(self, project: VideoProject, session: Optional[Session] = None) -> Dict[str, Any]:
        """
        Performs multi-dimensional originality assessment on a VideoProject.
        Returns a dictionary with:
          - originality_score (0-100 heuristic indicator)
          - creative_elements: dict of verified creative components
          - indicators: list of detected positive & negative traits
          - findings: list of structured findings compatible with MonetizationFinding
        """
        findings: List[Dict[str, Any]] = []
        positive_indicators: List[str] = []
        negative_indicators: List[str] = []
        creative_points = 0
        total_possible = 100

        # -------------------------------------------------------------
        # 1. Script & Narration Evaluation
        # -------------------------------------------------------------
        script: Optional[Script] = getattr(project, "script", None)
        if script is None and session and project.script_id:
            script = session.get(Script, project.script_id)

        if not script:
            negative_indicators.append("missing_script")
            findings.append({
                "severity": FindingSeverity.HIGH.value,
                "description": "Video project has no linked script. Originality cannot be verified.",
                "category": "originality",
                "location": "script",
                "script_id": None,
                "recommendation": "Attach an approved original script before assessment."
            })
        else:
            narration = (script.full_narration or "").strip()
            word_count = script.word_count or len(narration.split())

            if word_count < 30:
                negative_indicators.append("minimal_script_length")
                findings.append({
                    "severity": FindingSeverity.MEDIUM.value,
                    "description": f"Script narration is very short ({word_count} words). Short-form videos with minimal commentary face reused-content scrutiny.",
                    "category": "originality",
                    "location": "script",
                    "script_id": script.id,
                    "recommendation": "Expand narrative commentary to at least 45-90 words with structured analysis."
                })
            else:
                creative_points += 25
                positive_indicators.append(f"substantial_narration_{word_count}_words")
                findings.append({
                    "severity": FindingSeverity.INFO.value,
                    "description": f"Original full script present ({word_count} words) with structured narrative flow.",
                    "category": "originality",
                    "location": "script",
                    "script_id": script.id,
                    "recommendation": None
                })

            # Check for tactical depth & original football analysis
            narration_lower = narration.lower()
            tactical_matches = [kw for kw in TACTICAL_KEYWORDS if re.search(rf"\b{re.escape(kw)}\b", narration_lower)]
            if len(tactical_matches) >= 2:
                creative_points += 20
                positive_indicators.append("tactical_analysis_depth")
                findings.append({
                    "severity": FindingSeverity.INFO.value,
                    "description": f"Script features tactical football analysis concepts: {', '.join(tactical_matches[:5])}.",
                    "category": "originality",
                    "location": "script",
                    "script_id": script.id,
                    "recommendation": None
                })
            elif len(tactical_matches) == 1:
                creative_points += 10
                positive_indicators.append("moderate_football_depth")
            else:
                findings.append({
                    "severity": FindingSeverity.LOW.value,
                    "description": "Script contains purely descriptive event narrative without tactical or statistical depth.",
                    "category": "originality",
                    "location": "script",
                    "script_id": script.id,
                    "recommendation": "Incorporate tactical rationale, tactical drawings, or comparative player statistics."
                })

            # Check narrative structure segments
            segments = script.segments or []
            if len(segments) >= 3:
                creative_points += 15
                positive_indicators.append("multi_segment_storytelling")
            elif len(segments) == 0:
                negative_indicators.append("unsegmented_narration")

        # -------------------------------------------------------------
        # 2. Audio Narration Originality
        # -------------------------------------------------------------
        audio: Optional[AudioAsset] = getattr(project, "audio_asset", None)
        if audio is None and session and project.audio_asset_id:
            audio = session.get(AudioAsset, project.audio_asset_id)

        if not audio:
            negative_indicators.append("missing_audio_asset")
            findings.append({
                "severity": FindingSeverity.HIGH.value,
                "description": "Video project is missing master narration audio.",
                "category": "originality",
                "location": "audio",
                "audio_asset_id": None,
                "recommendation": "Generate AI narration or upload creator voiceover recording."
            })
        else:
            if audio.narration_method in ["own_voice_recording", "own_voice_upload"]:
                creative_points += 20
                positive_indicators.append("creator_human_voiceover")
                findings.append({
                    "severity": FindingSeverity.INFO.value,
                    "description": "Authentic creator human voiceover detected. Significantly strengthens original value proposition.",
                    "category": "originality",
                    "location": "audio",
                    "audio_asset_id": audio.id,
                    "recommendation": None
                })
            else:
                creative_points += 10
                positive_indicators.append("custom_ai_voice_synthesis")
                findings.append({
                    "severity": FindingSeverity.INFO.value,
                    "description": f"AI synthesized voice narration ({audio.voice_engine or 'custom'}).",
                    "category": "originality",
                    "location": "audio",
                    "audio_asset_id": audio.id,
                    "recommendation": "Ensure platform AI disclosure toggle is enabled if required."
                })

        # -------------------------------------------------------------
        # 3. Visual Assets & Graphical Transformation
        # -------------------------------------------------------------
        scenes: List[StoryboardScene] = getattr(project, "scenes", []) or []
        if not scenes and session:
            scenes = session.query(StoryboardScene).filter_by(project_id=project.id).order_by(StoryboardScene.scene_order).all()

        if not scenes:
            negative_indicators.append("no_storyboard_scenes")
            findings.append({
                "severity": FindingSeverity.HIGH.value,
                "description": "Project has no storyboard scenes. Visual originality cannot be determined.",
                "category": "originality",
                "location": "scenes",
                "recommendation": "Generate storyboard scenes with custom graphics."
            })
        else:
            total_scenes = len(scenes)
            custom_graphics_count = 0
            unverified_assets_count = 0

            for scene in scenes:
                visual: Optional[VisualAsset] = getattr(scene, "visual_asset", None)
                if visual is None and session and scene.asset_id:
                    visual = session.get(VisualAsset, scene.asset_id)

                if visual:
                    # Check for custom graphics types
                    if visual.asset_type in ["graphic_card", "player_card", "stat_card", "pitch_diagram", "tactical_arrow", "club_comparison"]:
                        custom_graphics_count += 1
                    if visual.source_type == "synthetic_generated":
                        custom_graphics_count += 1

                    if visual.verification_status != "verified":
                        unverified_assets_count += 1
                elif scene.generated_asset_path:
                    custom_graphics_count += 1

            if custom_graphics_count >= max(1, total_scenes // 2):
                creative_points += 20
                positive_indicators.append(f"custom_graphics_{custom_graphics_count}_of_{total_scenes}_scenes")
                findings.append({
                    "severity": FindingSeverity.INFO.value,
                    "description": f"High proportion of custom graphics and tactical telestrations ({custom_graphics_count}/{total_scenes} scenes).",
                    "category": "originality",
                    "location": "storyboard",
                    "recommendation": None
                })
            else:
                findings.append({
                    "severity": FindingSeverity.LOW.value,
                    "description": f"Few custom graphics cards detected ({custom_graphics_count}/{total_scenes} scenes). Using mostly static imagery or templates without bespoke data cards.",
                    "category": "originality",
                    "location": "storyboard",
                    "recommendation": "Add animated player stat cards, pitch telestrations, or tactical comparison graphics."
                })

        # Calculate final originality heuristic score (capped at 100)
        originality_score = min(100, max(0, creative_points))

        # Overall originality risk level:
        # High originality score -> LOW risk of unoriginality
        if originality_score >= 70:
            risk_level = "low"
        elif originality_score >= 40:
            risk_level = "medium"
        else:
            risk_level = "high"

        return {
            "originality_score": originality_score,
            "risk_level": risk_level,
            "positive_indicators": positive_indicators,
            "negative_indicators": negative_indicators,
            "findings": findings,
            "disclaimer": "Automated originality indicator is an advisory heuristic only, not legal or platform monetization clearance."
        }


originality_analyzer = OriginalityAnalyzer()

"""
FootyFlow AI - Reused Content Analyzer Service (Phase 7 – Stage 2)
Detects potential reused-content risks, mass-produced video templates,
script repetition, audio narration recycling, and unoriginal compilation patterns.

DISCLAIMER: Identical hashes or similarity heuristics identify potential content overlap,
not definitive copyright infringement or platform violation. Legitimate channel branding
and recurring templates are excluded from negative findings.
"""

from typing import List, Dict, Any, Optional
import hashlib
from difflib import SequenceMatcher
from sqlalchemy.orm import Session

from backend.models.video import VideoProject, VisualAsset, StoryboardScene
from backend.models.script import Script
from backend.models.audio import AudioAsset
from backend.models.monetization import FindingSeverity


class ReusedContentAnalyzer:
    """
    Evaluates video projects for repetitive, mass-produced, or reused content patterns.
    """

    def analyze(self, session: Session, project: VideoProject) -> Dict[str, Any]:
        """
        Analyzes a VideoProject against historical projects in the database.
        Returns:
          - is_reused: bool
          - overlap_score: float (0.0 to 1.0)
          - findings: list of structured finding dicts
        """
        findings: List[Dict[str, Any]] = []
        highest_similarity = 0.0

        # -------------------------------------------------------------
        # 1. Script Narration Duplication Check
        # -------------------------------------------------------------
        if project.script_id:
            script = session.get(Script, project.script_id)
            if script and script.full_narration:
                current_narration = script.full_narration.strip()
                current_norm = " ".join(current_narration.lower().split())

                # Find all other video projects with scripts
                other_projects = (
                    session.query(VideoProject)
                    .filter(VideoProject.id != project.id, VideoProject.script_id.isnot(None))
                    .all()
                )

                for other in other_projects:
                    other_script = session.get(Script, other.script_id)
                    if other_script and other_script.full_narration:
                        other_norm = " ".join(other_script.full_narration.strip().lower().split())

                        # Exact match check
                        if current_norm == other_norm:
                            highest_similarity = max(highest_similarity, 1.0)
                            findings.append({
                                "severity": FindingSeverity.HIGH.value,
                                "description": f"Exact script narration matches historical project ID #{other.id} ('{other.title}'). Platforms penalize identical uploaded voiceover narration.",
                                "category": "reused_content",
                                "location": "script",
                                "script_id": script.id,
                                "evidence": {"matched_project_id": other.id, "match_type": "exact_narration"},
                                "recommendation": "Rewrite script hook and narrative angle to ensure unique commentary."
                            })
                            break
                        else:
                            # Fuzzy similarity check
                            ratio = SequenceMatcher(None, current_norm, other_norm).quick_ratio()
                            if ratio > 0.85:
                                highest_similarity = max(highest_similarity, ratio)
                                findings.append({
                                    "severity": FindingSeverity.MEDIUM.value,
                                    "description": f"High narration similarity ({int(ratio * 100)}%) detected with project ID #{other.id} ('{other.title}').",
                                    "category": "reused_content",
                                    "location": "script",
                                    "script_id": script.id,
                                    "evidence": {"matched_project_id": other.id, "similarity_ratio": ratio},
                                    "recommendation": "Differentiate commentary, statistics, or debate perspective."
                                })
                                break

                if not any(f["category"] == "reused_content" and f["location"] == "script" for f in findings):
                    findings.append({
                        "severity": FindingSeverity.INFO.value,
                        "description": "Script narration is unique across creator project repository.",
                        "category": "reused_content",
                        "location": "script",
                        "script_id": script.id,
                        "recommendation": None
                    })
        else:
            findings.append({
                "severity": FindingSeverity.HIGH.value,
                "description": "Project has no linked script. Cannot verify uniqueness against reused-content rules.",
                "category": "reused_content",
                "location": "script",
                "recommendation": "Link an approved script."
            })

        # -------------------------------------------------------------
        # 2. Audio Narration Reuse Check
        # -------------------------------------------------------------
        if project.audio_asset_id:
            duplicate_audio_projects = (
                session.query(VideoProject)
                .filter(VideoProject.id != project.id, VideoProject.audio_asset_id == project.audio_asset_id)
                .all()
            )
            if duplicate_audio_projects:
                matched_ids = [p.id for p in duplicate_audio_projects]
                findings.append({
                    "severity": FindingSeverity.HIGH.value,
                    "description": f"Identical narration audio asset ID #{project.audio_asset_id} is reused across project(s) {matched_ids}. Uploading identical audio files across multiple videos triggers platform duplicate content flags.",
                    "category": "reused_content",
                    "location": "audio",
                    "audio_asset_id": project.audio_asset_id,
                    "evidence": {"reused_in_project_ids": matched_ids},
                    "recommendation": "Synthesize or record bespoke narration for each video project."
                })
        else:
            findings.append({
                "severity": FindingSeverity.HIGH.value,
                "description": "Project has no linked audio asset.",
                "category": "reused_content",
                "location": "audio",
                "recommendation": "Attach audio asset."
            })

        # -------------------------------------------------------------
        # 3. Visual Assets Reuse vs Legitimate Branding
        # -------------------------------------------------------------
        scenes = (
            session.query(StoryboardScene)
            .filter_by(project_id=project.id)
            .order_by(StoryboardScene.scene_order)
            .all()
        )

        total_scenes = len(scenes)
        reused_visual_count = 0
        branding_count = 0

        for scene in scenes:
            if scene.asset_id:
                visual = session.get(VisualAsset, scene.asset_id)
                if visual:
                    # Check if asset is tagged or configured as recurring branding
                    tags = visual.tags or []
                    is_branding = any(t in ["branding", "watermark", "channel_logo", "intro_badge", "outro_cta"] for t in tags)
                    if is_branding or visual.asset_type in ["watermark", "background"]:
                        branding_count += 1
                        continue

                    # Check if this non-branding visual asset was used in other projects
                    other_scene = (
                        session.query(StoryboardScene)
                        .filter(StoryboardScene.project_id != project.id, StoryboardScene.asset_id == visual.id)
                        .first()
                    )
                    if other_scene:
                        reused_visual_count += 1

        if total_scenes > 0 and reused_visual_count >= (total_scenes * 0.7):
            findings.append({
                "severity": FindingSeverity.MEDIUM.value,
                "description": f"Over 70% of visual assets ({reused_visual_count}/{total_scenes}) are identical to assets in other projects. Ensure overall video sequence has distinct editorial transformation.",
                "category": "reused_content",
                "location": "scenes",
                "recommendation": "Introduce unique player statistics, tactical diagrams, or updated club comparison cards."
            })
        elif branding_count > 0:
            findings.append({
                "severity": FindingSeverity.INFO.value,
                "description": f"Identified {branding_count} legitimate channel branding assets (watermarks/logos). Legitimate branding is exempt from reused content penalties.",
                "category": "reused_content",
                "location": "branding",
                "recommendation": None
            })

        # -------------------------------------------------------------
        # 4. Repeated Video Template Pattern
        # -------------------------------------------------------------
        if project.template_id:
            same_template_count = (
                session.query(VideoProject)
                .filter(VideoProject.template_id == project.template_id)
                .count()
            )
            if same_template_count > 20:
                findings.append({
                    "severity": FindingSeverity.LOW.value,
                    "description": f"Template #{project.template_id} has been used across {same_template_count} projects. Ensure visual layouts have varied color accents or animation pacing.",
                    "category": "reused_content",
                    "location": "template",
                    "recommendation": "Vary template styles, motion effects, and color themes across short batches."
                })

        return {
            "is_reused": highest_similarity >= 0.85 or reused_visual_count >= max(1, total_scenes * 0.7),
            "highest_similarity": highest_similarity,
            "findings": findings
        }


reused_content_analyzer = ReusedContentAnalyzer()

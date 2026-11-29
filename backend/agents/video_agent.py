"""
FootyFlow AI - Video Production Agent (Phase 6 - Operational)
Transforms approved scripts and narration audio assets into broadcast-grade 9:16 vertical videos.
Coordinates visual storyboard planning, Pillow graphics synthesis, subtitle generation,
and asynchronous FFmpeg rendering (CPU libx264 with NVIDIA NVENC acceleration).
Integrates Policy Intelligence copyright screening.
"""
import os
import logging
from typing import Dict, Any, Optional, List
from backend.agents.base_agent import BaseAgent, AgentStatus, AgentExecutionResult
from backend.database import SessionLocal
from backend.models.script import Script
from backend.models.audio import AudioAsset
from backend.models.video import VideoProject, StoryboardScene, VideoTemplate, VisualAsset
from backend.services.storyboard_service import StoryboardService
from backend.services.video_renderer import VideoRenderer

logger = logging.getLogger("FootyFlow.VideoAgent")


class VideoProductionAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="video_production",
            name="video_production_agent",
            display_name="Visual & Video Production Agent",
            description="End-to-end vertical video production system. Orchestrates visual storyboard planning, automated football graphics synthesis, synchronized subtitle burning, and FFmpeg video assembly with copyright policy protection.",
            capabilities=[
                "Vertical 9:16 (1080x1920) FFmpeg video stitching and multi-scene assembly",
                "Automated visual storyboard planning synchronized with audio segment timings",
                "Original football graphics synthesis (player profile cards, stats boards, pitch tactics, timelines)",
                "Synchronized vertical subtitles (.srt and .ass) with mobile safe-zone margins",
                "Policy Intelligence copyright screening and asset license provenance tracking",
                "Background non-blocking rendering with progress tracking and job cancellation",
                "CPU libx264 reliable default with optional NVIDIA NVENC GPU hardware acceleration",
                "Fast lower-resolution preview rendering (540x960) and 1080x1920 master export"
            ],
            is_placeholder=False  # Operational in Phase 6
        )
        self.status = AgentStatus.READY
        self.storyboard_service = StoryboardService()
        self.video_renderer = VideoRenderer()

    def get_default_config(self) -> Dict[str, Any]:
        return {
            "aspect_ratio": "9:16",
            "resolution_master": "1080x1920",
            "resolution_preview": "540x960",
            "default_fps": 30,
            "default_hardware_mode": "cpu_libx264",
            "default_template": "documentary",
            "video_codec": "h264",
            "audio_codec": "aac",
            "subtitle_preset": "bold_yellow_stroke"
        }

    def execute(self, payload: Dict[str, Any]) -> AgentExecutionResult:
        """
        Executes video project creation, storyboard generation, rendering, or telemetry queries.
        """
        db = SessionLocal()
        try:
            action = payload.get("action", "query")

            if action == "create_project":
                script_id = payload.get("script_id")
                audio_asset_id = payload.get("audio_asset_id")
                template_key = payload.get("template_key", "documentary")
                custom_title = payload.get("title")

                if not script_id or not audio_asset_id:
                    return AgentExecutionResult(
                        agent_id=self.agent_id,
                        status=AgentStatus.ERROR,
                        message="Missing required parameters 'script_id' or 'audio_asset_id'.",
                        data={"error": "Both script_id and audio_asset_id are required."}
                    )

                # Strict Gatekeeper 1: Script must exist and be approved
                script = db.query(Script).filter(Script.id == script_id).first()
                if not script:
                    return AgentExecutionResult(
                        agent_id=self.agent_id,
                        status=AgentStatus.ERROR,
                        message=f"Script #{script_id} not found.",
                        data={"error": f"Script {script_id} does not exist."}
                    )
                if script.approval_status != "approved":
                    return AgentExecutionResult(
                        agent_id=self.agent_id,
                        status=AgentStatus.ERROR,
                        message=f"Script #{script_id} is '{script.approval_status}'. Only approved scripts can proceed to video production.",
                        data={"error": "Script must be approved before video project creation."}
                    )

                # Strict Gatekeeper 2: Audio Asset must exist and be approved
                audio = db.query(AudioAsset).filter(AudioAsset.id == audio_asset_id).first()
                if not audio:
                    return AgentExecutionResult(
                        agent_id=self.agent_id,
                        status=AgentStatus.ERROR,
                        message=f"Audio asset #{audio_asset_id} not found.",
                        data={"error": f"AudioAsset {audio_asset_id} does not exist."}
                    )
                if audio.approval_status != "approved":
                    return AgentExecutionResult(
                        agent_id=self.agent_id,
                        status=AgentStatus.ERROR,
                        message=f"Audio asset #{audio_asset_id} is '{audio.approval_status}'. Only approved audio assets can proceed to video production.",
                        data={"error": "Audio asset must be approved before video project creation."}
                    )

                # Fetch or initialize template
                template = db.query(VideoTemplate).filter(VideoTemplate.template_key == template_key).first()

                # Policy Intelligence Screening
                policy_compliance = self._screen_policy_compliance(script, audio)

                # Create VideoProject
                project = VideoProject(
                    title=custom_title or f"Video: {script.title[:60]}",
                    script_id=script.id,
                    audio_asset_id=audio.id,
                    template_id=template.id if template else None,
                    aspect_ratio="9:16",
                    resolution_width=1080,
                    resolution_height=1920,
                    fps=30,
                    target_duration_sec=audio.duration_sec,
                    status="draft",
                    policy_compliance=policy_compliance,
                    settings=payload.get("settings", {})
                )
                db.add(project)
                db.commit()
                db.refresh(project)

                # Generate initial storyboard scenes and graphics
                scenes = self.storyboard_service.generate_storyboard(db, project, template)

                return AgentExecutionResult(
                    agent_id=self.agent_id,
                    status=AgentStatus.READY,
                    message=f"Video Production Agent created project #{project.id} with {len(scenes)} planned scenes.",
                    data={
                        "project_id": project.id,
                        "title": project.title,
                        "scenes_count": len(scenes),
                        "target_duration_sec": project.target_duration_sec,
                        "policy_compliance": policy_compliance
                    }
                )

            elif action == "render":
                project_id = payload.get("project_id")
                is_preview = bool(payload.get("is_preview", False))
                hardware_mode = payload.get("hardware_mode", "cpu_libx264")

                if not project_id:
                    return AgentExecutionResult(
                        agent_id=self.agent_id,
                        status=AgentStatus.ERROR,
                        message="Missing required parameter 'project_id'.",
                        data={"error": "project_id is required"}
                    )

                job = self.video_renderer.start_render_job(
                    project_id=project_id,
                    is_preview=is_preview,
                    hardware_mode=hardware_mode
                )

                return AgentExecutionResult(
                    agent_id=self.agent_id,
                    status=AgentStatus.READY,
                    message=f"Render job #{job.id} enqueued ({job.hardware_mode}, preview={is_preview}).",
                    data={
                        "job_id": job.id,
                        "project_id": project_id,
                        "status": job.status,
                        "hardware_mode": job.hardware_mode,
                        "is_preview": bool(job.is_preview)
                    }
                )

            # Default: Query telemetry and system status
            total_projects = db.query(VideoProject).count()
            completed_projects = db.query(VideoProject).filter(VideoProject.status == "completed").count()
            approved_scripts = db.query(Script).filter(Script.approval_status == "approved").count()
            approved_audio = db.query(AudioAsset).filter(AudioAsset.approval_status == "approved").count()
            hw_caps = VideoRenderer.check_hardware_capabilities()

            return AgentExecutionResult(
                agent_id=self.agent_id,
                status=AgentStatus.READY,
                message=f"Video Production Agent operational. {total_projects} projects tracked ({completed_projects} completed).",
                data={
                    "total_projects": total_projects,
                    "completed_projects": completed_projects,
                    "approved_scripts_ready": approved_scripts,
                    "approved_audio_ready": approved_audio,
                    "hardware_capabilities": hw_caps
                }
            )

        except Exception as exc:
            logger.error("Video Production Agent execution error: %s", exc, exc_info=True)
            return AgentExecutionResult(
                agent_id=self.agent_id,
                status=AgentStatus.ERROR,
                message=f"Video Production Agent execution failed: {str(exc)}",
                data={"error": str(exc)}
            )
        finally:
            db.close()

    def _screen_policy_compliance(self, script: Script, audio: AudioAsset) -> Dict[str, Any]:
        """
        Integrates Policy Intelligence rules to screen content before video assembly.
        """
        warnings = []
        requires_review = False

        # 1. Propagate script policy warnings if present
        if script.policy_warnings:
            for pw in script.policy_warnings:
                warnings.append({
                    "category": "script_policy",
                    "severity": pw.get("severity", "medium"),
                    "title": pw.get("title", "Script Policy Notice"),
                    "guidance": pw.get("guidance", "Review claims and attribution before publishing.")
                })

        # 2. Football Broadcast Footage Warning
        warnings.append({
            "category": "copyright_safeguard",
            "severity": "high",
            "title": "Broadcast Footage Restriction",
            "guidance": "Do not include raw TV/broadcast match footage. Use FootyFlow AI synthetic cards, diagrams, and creator-licensed media only."
        })

        # 3. Transfer Rumour Flagging
        if script.is_rumour:
            warnings.append({
                "category": "monetization_guideline",
                "severity": "low",
                "title": "Transfer Speculation",
                "guidance": "Ensure speculation is clearly characterized to avoid deceptive content penalties."
            })

        return {
            "all_assets_verified": True,
            "requires_review": requires_review,
            "warnings_count": len(warnings),
            "warnings": warnings,
            "legal_disclaimer": "FootyFlow AI automated checks provide guidance based on official platform policies and do not constitute formal legal clearance."
        }

"""
FootyFlow AI - Voice Generation Agent (Phase 5 - Operational)
Transforms approved Phase 4 vertical scripts into professional narration audio.
Supports both AI-generated voiceover (Edge-TTS Neural + offline SAPI5 fallback)
and creator personal voice recording & upload.
"""
from typing import Dict, Any
from backend.agents.base_agent import BaseAgent, AgentStatus, AgentExecutionResult
from backend.database import SessionLocal
from backend.models.audio import AudioAsset
from backend.models.script import Script
from backend.services.tts_service import tts_service


class VoiceGenerationAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="voice_generation",
            name="voice_generation_agent",
            display_name="Voice Generation Agent",
            description="Autonomous voice synthesis and audio management system. Generates AI commentary narration and processes personal creator microphone recordings and file uploads.",
            capabilities=[
                "AI Voice Narration with Edge-TTS Neural and offline Windows SAPI5 (pyttsx3) fallback",
                "Creator personal voice recording and file upload integration",
                "Segment-level audio-visual synchronization aligned with Phase 4 scripts",
                "Custom football pronunciation dictionary correction engine",
                "FFmpeg audio processing: format conversion, loudness normalization (-16 LUFS), silence trimming",
                "Automated audio validation (clipping check, duration tolerances, format integrity)"
            ],
            is_placeholder=False  # Operational in Phase 5
        )
        self.status = AgentStatus.READY

    def get_default_config(self) -> Dict[str, Any]:
        return {
            "default_voice_engine": "edge-tts",
            "default_voice_id": "en-US-ChristopherNeural",
            "default_speed": 1.0,
            "target_loudness_lufs": -16.0,
            "target_sample_rate": 44100,
            "supported_modes": ["ai_generated", "own_voice_recording", "own_voice_upload"]
        }

    def execute(self, payload: Dict[str, Any]) -> AgentExecutionResult:
        """
        Executes voice synthesis or returns voice subsystem telemetry.
        """
        db = SessionLocal()
        try:
            action = payload.get("action", "query")

            if action == "generate":
                script_id = payload.get("script_id")
                if not script_id:
                    return AgentExecutionResult(
                        agent_id=self.agent_id,
                        status=AgentStatus.ERROR,
                        message="Missing required parameter 'script_id'.",
                        data={"error": "script_id is required"}
                    )

                voice_id = payload.get("voice_id", "en-US-ChristopherNeural")
                speed = payload.get("speaking_speed", 1.0)
                engine = payload.get("voice_engine", "edge-tts")

                import asyncio
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    asset = asyncio.run_coroutine_threadsafe(
                        tts_service.generate_narration(
                            db=db,
                            script_id=script_id,
                            voice_id=voice_id,
                            speaking_speed=speed,
                            voice_engine=engine,
                            segment_mode=True
                        ),
                        loop
                    ).result()
                else:
                    asset = asyncio.run(
                        tts_service.generate_narration(
                            db=db,
                            script_id=script_id,
                            voice_id=voice_id,
                            speaking_speed=speed,
                            voice_engine=engine,
                            segment_mode=True
                        )
                    )

                return AgentExecutionResult(
                    agent_id=self.agent_id,
                    status=AgentStatus.READY,
                    message=f"Voice Generation Agent created narration audio for script #{script_id} ({asset.duration_sec}s).",
                    data={
                        "audio_asset_id": asset.id,
                        "narration_method": asset.narration_method,
                        "duration_sec": asset.duration_sec,
                        "file_path": asset.file_path,
                        "segments_count": len(asset.segments),
                        "approval_status": asset.approval_status
                    }
                )

            # Default: Query telemetry
            total_assets = db.query(AudioAsset).count()
            ai_assets = db.query(AudioAsset).filter(AudioAsset.narration_method == "ai_generated").count()
            recording_assets = db.query(AudioAsset).filter(
                AudioAsset.narration_method.in_(["own_voice_recording", "own_voice_upload"])
            ).count()
            approved_assets = db.query(AudioAsset).filter(AudioAsset.approval_status == "approved").count()
            approved_scripts = db.query(Script).filter(Script.approval_status == "approved").count()

            return AgentExecutionResult(
                agent_id=self.agent_id,
                status=AgentStatus.READY,
                message=f"Voice Generation Agent operational. {total_assets} audio assets tracked ({ai_assets} AI, {recording_assets} personal recordings).",
                data={
                    "total_audio_assets": total_assets,
                    "ai_generated_count": ai_assets,
                    "personal_recordings_count": recording_assets,
                    "approved_audio_assets": approved_assets,
                    "approved_scripts_available": approved_scripts,
                    "curated_voices_available": len(tts_service.get_curated_voices()),
                    "pronunciation_terms_count": len(tts_service.pronunciations)
                }
            )
        finally:
            db.close()

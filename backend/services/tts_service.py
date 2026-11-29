"""
FootyFlow AI - AI Text-to-Speech (TTS) Service (Phase 5)
Provides high-quality football narration using Edge-TTS Neural voices with
offline Windows SAPI5 (pyttsx3) fallback, custom football pronunciation dictionary,
segment-level synchronization, and audio normalization.
"""
import os
import re
import asyncio
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from backend.models.script import Script
from backend.models.audio import AudioAsset, AudioSegment, VoiceProfile
from backend.services.audio_processor import audio_processor, SEGMENTS_DIR, PROCESSED_DIR
from backend.services.audio_validator import audio_validator

logger = logging.getLogger("FootyFlow.TTSService")

# ---------------------------------------------------------------------------
# Default Football Pronunciation Dictionary
# ---------------------------------------------------------------------------
DEFAULT_FOOTBALL_PRONUNCIATIONS: Dict[str, str] = {
    "Mbappé": "M-bah-pay",
    "Mbappe": "M-bah-pay",
    "Kylian": "Kilian",
    "De Bruyne": "De Broy-nuh",
    "Szczęsny": "Shes-nee",
    "Szczesny": "Shes-nee",
    "Gündoğan": "Goon-doh-wahn",
    "Gundogan": "Goon-doh-wahn",
    "Arda Güler": "Arda Goo-ler",
    "Güler": "Goo-ler",
    "Lamine Yamal": "Lah-meen Yah-mahl",
    "Yamal": "Yah-mahl",
    "Bernabéu": "Bair-nah-bay-oo",
    "Bernabeu": "Bair-nah-bay-oo",
    "Camp Nou": "Camp Now",
    "xG": "expected goals",
    "UCL": "U C L",
    "EPL": "Premier League",
    "Simeone": "See-me-oh-nay",
    "Slot": "Slaht",
    "Odegaard": "Oh-deh-gard",
    "Ødegaard": "Oh-deh-gard",
    "Saliba": "Sah-lee-bah",
    "Haaland": "Hah-lahnd",
    "Vinicius": "Vee-nee-see-us",
    "Vini Jr": "Vini Junior",
    "Ancelotti": "An-che-lot-tee",
}

# ---------------------------------------------------------------------------
# Curated AI Voice Personas
# ---------------------------------------------------------------------------
CURATED_VOICES: List[Dict[str, Any]] = [
    {
        "profile_key": "christopher_us",
        "display_name": "Christopher (US High-Energy Sports)",
        "engine": "edge-tts",
        "voice_id": "en-US-ChristopherNeural",
        "gender": "Male",
        "accent": "US",
        "recommended_speed": 1.05,
        "description": "Dynamic, authoritative sports broadcast voice tailored for fast-paced vertical hooks.",
        "is_default": 1
    },
    {
        "profile_key": "ryan_uk",
        "display_name": "Ryan (UK British Commentary)",
        "engine": "edge-tts",
        "voice_id": "en-GB-RyanNeural",
        "gender": "Male",
        "accent": "UK",
        "recommended_speed": 1.0,
        "description": "Authentic British football commentary tone, ideal for Premier League and Champions League deep dives.",
        "is_default": 0
    },
    {
        "profile_key": "guy_us",
        "display_name": "Guy (US Conversational Narrative)",
        "engine": "edge-tts",
        "voice_id": "en-US-GuyNeural",
        "gender": "Male",
        "accent": "US",
        "recommended_speed": 1.0,
        "description": "Warm, engaging storyteller tone suitable for player career journeys and football history lore.",
        "is_default": 0
    },
    {
        "profile_key": "sonia_uk",
        "display_name": "Sonia (UK Analytical Broadcast)",
        "engine": "edge-tts",
        "voice_id": "en-GB-SoniaNeural",
        "gender": "Female",
        "accent": "UK",
        "recommended_speed": 1.0,
        "description": "Sharp, analytical British broadcast voice ideal for tactical breakdowns and statistical radars.",
        "is_default": 0
    },
    {
        "profile_key": "jenny_us",
        "display_name": "Jenny (US Clear Narrative)",
        "engine": "edge-tts",
        "voice_id": "en-US-JennyNeural",
        "gender": "Female",
        "accent": "US",
        "recommended_speed": 1.0,
        "description": "High-clarity engaging female narrator for general football explainers.",
        "is_default": 0
    },
    {
        "profile_key": "offline_david",
        "display_name": "Microsoft David (Windows SAPI5 Offline)",
        "engine": "pyttsx3",
        "voice_id": "David",
        "gender": "Male",
        "accent": "US",
        "recommended_speed": 1.0,
        "description": "Built-in offline Windows TTS engine. Operates 100% locally with zero internet connectivity.",
        "is_default": 0
    }
]


class TTSService:
    """
    Manages speech synthesis for football vertical scripts.
    """

    def __init__(self):
        self.pronunciations = dict(DEFAULT_FOOTBALL_PRONUNCIATIONS)

    def apply_pronunciation_fixes(self, text: str) -> str:
        """
        Replaces football terms and names with phonetic alternatives to prevent TTS mispronunciations.
        """
        result = text
        for term, phonetic in self.pronunciations.items():
            pattern = rf"\b{re.escape(term)}\b"
            result = re.sub(pattern, phonetic, result, flags=re.IGNORECASE)
        return result

    def get_curated_voices(self) -> List[Dict[str, Any]]:
        """Returns registered voice options."""
        return list(CURATED_VOICES)

    async def _synthesize_edge_tts(self, text: str, output_path: str, voice_id: str, speed_multiplier: float = 1.0) -> bool:
        """
        Synthesizes speech using edge-tts.
        """
        try:
            import edge_tts

            # Convert speed multiplier to edge-tts rate format (e.g. +5%, -10%)
            pct_change = round((speed_multiplier - 1.0) * 100)
            rate_str = f"+{pct_change}%" if pct_change >= 0 else f"{pct_change}%"

            communicate = edge_tts.Communicate(text=text, voice=voice_id, rate=rate_str)
            await communicate.save(output_path)
            return os.path.exists(output_path) and os.path.getsize(output_path) > 500
        except Exception as exc:
            logger.warning("edge-tts synthesis failed with voice '%s': %s", voice_id, exc)
            return False

    def _synthesize_pyttsx3(self, text: str, output_path: str, speed_multiplier: float = 1.0) -> bool:
        """
        Synthesizes speech using offline Windows SAPI5 (pyttsx3) engine.
        """
        try:
            import pyttsx3
            engine = pyttsx3.init()
            # Default rate is ~200 wpm
            base_rate = engine.getProperty("rate")
            engine.setProperty("rate", int(base_rate * speed_multiplier))
            engine.save_to_file(text, output_path)
            engine.runAndWait()
            return os.path.exists(output_path) and os.path.getsize(output_path) > 500
        except Exception as exc:
            logger.warning("pyttsx3 offline synthesis failed: %s", exc)
            return False

    async def generate_narration(
        self,
        db: Session,
        script_id: int,
        voice_id: str = "en-US-ChristopherNeural",
        speaking_speed: float = 1.0,
        voice_engine: str = "edge-tts",
        segment_mode: bool = True
    ) -> AudioAsset:
        """
        Generates full narration audio for an approved script.
        Creates segment-by-segment audio clips, concatenates them into a master track,
        normalizes audio with FFmpeg, validates quality, and persists records.
        """
        script = db.query(Script).filter(Script.id == script_id).first()
        if not script:
            raise ValueError(f"Script with ID {script_id} not found.")

        # Ensure script is approved
        if script.approval_status != "approved":
            raise ValueError(
                f"Script #{script_id} cannot be voiced because its status is '{script.approval_status}'. "
                "Only approved scripts may proceed to voice generation."
            )

        timestamp_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        script_segments = script.segments or []

        # Attempt segment-by-segment generation if segments exist and segment_mode is requested
        segment_records_data = []
        segment_audio_files = []
        actual_engine_used = voice_engine

        if segment_mode and len(script_segments) >= 2:
            current_start = 0.0
            all_segments_succeeded = True

            for idx, seg in enumerate(script_segments, start=1):
                seg_name = seg.get("segment_name", f"segment_{idx}")
                raw_text = seg.get("text", "")
                if not raw_text.strip():
                    continue

                pron_text = self.apply_pronunciation_fixes(raw_text)
                seg_filename = f"seg_s{script_id}_v{idx}_{timestamp_str}.mp3"
                seg_path = SEGMENTS_DIR / seg_filename

                # 1. Try Primary Engine (Edge-TTS)
                success = False
                if voice_engine == "edge-tts":
                    success = await self._synthesize_edge_tts(
                        text=pron_text,
                        output_path=str(seg_path),
                        voice_id=voice_id,
                        speed_multiplier=speaking_speed
                    )

                # 2. Offline Fallback to pyttsx3 if primary failed
                if not success:
                    seg_wav = SEGMENTS_DIR / f"seg_s{script_id}_v{idx}_{timestamp_str}.wav"
                    success = self._synthesize_pyttsx3(
                        text=pron_text,
                        output_path=str(seg_wav),
                        speed_multiplier=speaking_speed
                    )
                    if success:
                        seg_path = seg_wav
                        actual_engine_used = "pyttsx3"

                if success:
                    probe = audio_validator.probe_audio(str(seg_path))
                    seg_dur = probe.get("duration_sec", 3.0) if probe else 3.0
                    start = round(current_start, 2)
                    end = round(start + seg_dur, 2)
                    current_start = end

                    segment_audio_files.append(str(seg_path))
                    segment_records_data.append({
                        "segment_idx": idx,
                        "segment_name": seg_name,
                        "narration_text": raw_text,
                        "start_time_sec": start,
                        "end_time_sec": end,
                        "duration_sec": seg_dur,
                        "file_path": str(seg_path).replace("\\", "/")
                    })
                else:
                    all_segments_succeeded = False
                    break

            if all_segments_succeeded and segment_audio_files:
                # Concatenate segment audio files into single master track
                master_basename = f"ai_voice_s{script_id}_{timestamp_str}"
                concat_res = audio_processor.concatenate_segments(
                    segment_files=segment_audio_files,
                    output_filename=master_basename
                )
                if concat_res.get("success"):
                    master_path = concat_res["file_path"]
                    total_dur = concat_res["duration_sec"]
                else:
                    all_segments_succeeded = False

        # Fallback to full-narration synthesis if segment-by-segment was skipped or failed
        if not segment_audio_files or not all_segments_succeeded:
            full_text = self.apply_pronunciation_fixes(script.full_narration)
            master_filename = f"ai_voice_s{script_id}_{timestamp_str}.mp3"
            raw_master_path = PROCESSED_DIR / master_filename

            success = False
            if voice_engine == "edge-tts":
                success = await self._synthesize_edge_tts(
                    text=full_text,
                    output_path=str(raw_master_path),
                    voice_id=voice_id,
                    speed_multiplier=speaking_speed
                )

            if not success:
                raw_wav = PROCESSED_DIR / f"ai_voice_s{script_id}_{timestamp_str}.wav"
                success = self._synthesize_pyttsx3(
                    text=full_text,
                    output_path=str(raw_wav),
                    speed_multiplier=speaking_speed
                )
                if success:
                    raw_master_path = raw_wav
                    actual_engine_used = "pyttsx3"

            if not success:
                raise RuntimeError(
                    "Speech synthesis failed. Both Edge-TTS and offline pyttsx3 engines were unable to synthesize audio. "
                    "Ensure network connection or Windows SAPI5 audio service is running."
                )

            # Normalize master audio
            proc_res = audio_processor.process_and_normalize(
                input_file_path=str(raw_master_path),
                output_filename=f"ai_voice_s{script_id}_{timestamp_str}_norm",
                target_format="mp3"
            )
            master_path = proc_res["file_path"]
            total_dur = proc_res["duration_sec"]

            # Distribute proportional timings for segments
            from backend.services.recording_service import recording_service
            segment_records_data = recording_service._calculate_proportional_segments(script, total_dur)

        # Validate master audio
        val_result = audio_validator.validate_audio(
            file_path=master_path,
            script_duration_target_sec=script.duration_target_sec
        )

        probe_info = audio_validator.probe_audio(master_path) or {}

        # Persist AudioAsset
        asset = AudioAsset(
            script_id=script.id,
            narration_method="ai_generated",
            file_path=master_path,
            original_file_path=master_path,
            format="mp3",
            duration_sec=total_dur,
            sample_rate=probe_info.get("sample_rate", 44100),
            channels=probe_info.get("channels", 1),
            file_size_bytes=probe_info.get("file_size_bytes", os.path.getsize(master_path)),
            voice_engine=actual_engine_used,
            voice_id=voice_id,
            speaking_speed=speaking_speed,
            processing_status="processed",
            approval_status="pending",
            validation_results=val_result,
            timing_metadata={
                "voice_engine": actual_engine_used,
                "voice_id": voice_id,
                "speaking_speed": speaking_speed,
                "is_segmented": len(segment_records_data) > 1,
                "script_target_duration_sec": script.duration_target_sec,
                "measured_speaking_wpm": round((script.word_count / max(0.1, total_dur)) * 60, 1)
            }
        )
        db.add(asset)
        db.commit()
        db.refresh(asset)

        # Save child AudioSegment rows
        for s in segment_records_data:
            seg_row = AudioSegment(
                audio_asset_id=asset.id,
                segment_idx=s["segment_idx"],
                segment_name=s["segment_name"],
                narration_text=s["narration_text"],
                start_time_sec=s["start_time_sec"],
                end_time_sec=s["end_time_sec"],
                duration_sec=s["duration_sec"],
                file_path=s.get("file_path")
            )
            db.add(seg_row)

        db.commit()
        db.refresh(asset)
        return asset


tts_service = TTSService()

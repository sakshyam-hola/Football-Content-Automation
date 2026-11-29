"""
FootyFlow AI - Personal Voice Recording & Upload Service (Phase 5)
Handles user microphone recordings and audio file uploads.
Preserves original audio recordings, performs non-destructive FFmpeg normalization,
distributes proportional segment timings, and manages asset lifecycle.
"""
import os
import re
import base64
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from backend.models.script import Script
from backend.models.audio import AudioAsset, AudioSegment
from backend.services.audio_processor import audio_processor, ORIGINALS_DIR, PROCESSED_DIR
from backend.services.audio_validator import audio_validator, SUPPORTED_AUDIO_EXTENSIONS

logger = logging.getLogger("FootyFlow.RecordingService")


class RecordingService:
    """
    Manages user-provided personal narration (file uploads and browser recordings).
    """

    def _sanitize_filename(self, filename: str) -> str:
        """Strips dangerous characters and path traversal patterns."""
        clean = re.sub(r"[^\w\.-]", "_", filename)
        return clean.strip("._")

    def _calculate_proportional_segments(
        self,
        script: Script,
        total_duration_sec: float
    ) -> List[Dict[str, Any]]:
        """
        Distributes total recorded audio duration proportionally across script segments
        based on each segment's relative word count.
        """
        segments_raw = script.segments or []
        if not segments_raw:
            return [{
                "segment_idx": 1,
                "segment_name": "full_narration",
                "narration_text": script.full_narration,
                "start_time_sec": 0.0,
                "end_time_sec": round(total_duration_sec, 2),
                "duration_sec": round(total_duration_sec, 2)
            }]

        total_words = max(1, script.word_count)
        current_time = 0.0
        timed_segments = []

        for idx, seg in enumerate(segments_raw, start=1):
            text = seg.get("text", "")
            seg_words = max(1, len(re.findall(r"\b\w+\b", text)))
            seg_ratio = seg_words / total_words
            seg_dur = round(total_duration_sec * seg_ratio, 2)

            start = round(current_time, 2)
            end = round(start + seg_dur, 2)
            if idx == len(segments_raw):
                end = round(total_duration_sec, 2)
                seg_dur = round(end - start, 2)

            current_time = end
            timed_segments.append({
                "segment_idx": idx,
                "segment_name": seg.get("segment_name", f"segment_{idx}"),
                "narration_text": text,
                "start_time_sec": start,
                "end_time_sec": end,
                "duration_sec": seg_dur
            })

        return timed_segments

    def save_uploaded_audio(
        self,
        db: Session,
        script_id: int,
        file_bytes: bytes,
        original_filename: str
    ) -> AudioAsset:
        """
        Accepts uploaded voice file, preserves raw recording, normalizes audio,
        validates quality, and persists AudioAsset.
        """
        script = db.query(Script).filter(Script.id == script_id).first()
        if not script:
            raise ValueError(f"Script with ID {script_id} not found.")

        ext = Path(original_filename).suffix.lower()
        if ext not in SUPPORTED_AUDIO_EXTENSIONS:
            raise ValueError(f"Unsupported audio format '{ext}'. Supported: {', '.join(sorted(SUPPORTED_AUDIO_EXTENSIONS))}")

        # Check maximum upload size (25MB)
        if len(file_bytes) > 25 * 1024 * 1024:
            raise ValueError("Uploaded audio file exceeds maximum limit of 25MB.")

        timestamp_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        safe_base = self._sanitize_filename(Path(original_filename).stem)[:40]
        orig_filename = f"upload_s{script_id}_{timestamp_str}_{safe_base}{ext}"
        orig_path = ORIGINALS_DIR / orig_filename

        # 1. Save pristine original file
        with open(orig_path, "wb") as f:
            f.write(file_bytes)

        # 2. Process and normalize via FFmpeg
        proc_basename = f"voice_upload_s{script_id}_{timestamp_str}"
        proc_result = audio_processor.process_and_normalize(
            input_file_path=str(orig_path),
            output_filename=proc_basename,
            target_format="mp3",
            normalize_loudness=True,
            trim_silence=True
        )

        if not proc_result.get("success"):
            raise RuntimeError(f"Audio processing failed: {proc_result.get('error')}")

        processed_path = proc_result["file_path"]
        duration = proc_result["duration_sec"]

        # 3. Audio Validation against script target
        val_result = audio_validator.validate_audio(
            file_path=processed_path,
            script_duration_target_sec=script.duration_target_sec
        )

        # 4. Proportional segment timing alignment
        timed_segments = self._calculate_proportional_segments(script, duration)

        # 5. Persist AudioAsset
        asset = AudioAsset(
            script_id=script.id,
            narration_method="own_voice_upload",
            file_path=processed_path,
            original_file_path=str(orig_path).replace("\\", "/"),
            format="mp3",
            duration_sec=duration,
            sample_rate=proc_result.get("sample_rate", 44100),
            channels=proc_result.get("channels", 1),
            file_size_bytes=proc_result.get("file_size_bytes", len(file_bytes)),
            voice_engine="own_voice",
            voice_id="creator_microphone",
            speaking_speed=1.0,
            processing_status="processed",
            approval_status="pending",
            validation_results=val_result,
            timing_metadata={
                "upload_original_filename": original_filename,
                "upload_size_bytes": len(file_bytes),
                "script_target_duration_sec": script.duration_target_sec,
                "measured_speaking_wpm": round((script.word_count / max(0.1, duration)) * 60, 1)
            }
        )
        db.add(asset)
        db.commit()
        db.refresh(asset)

        # 6. Save AudioSegment rows
        for s in timed_segments:
            seg_row = AudioSegment(
                audio_asset_id=asset.id,
                segment_idx=s["segment_idx"],
                segment_name=s["segment_name"],
                narration_text=s["narration_text"],
                start_time_sec=s["start_time_sec"],
                end_time_sec=s["end_time_sec"],
                duration_sec=s["duration_sec"]
            )
            db.add(seg_row)

        db.commit()
        db.refresh(asset)
        return asset

    def save_recorded_audio(
        self,
        db: Session,
        script_id: int,
        audio_base64: str,
        format_ext: str = "wav"
    ) -> AudioAsset:
        """
        Accepts in-browser microphone recording payload (base64 encoded bytes).
        Decodes, preserves, normalizes, and stores asset.
        """
        script = db.query(Script).filter(Script.id == script_id).first()
        if not script:
            raise ValueError(f"Script with ID {script_id} not found.")

        # Strip any data URI prefix (e.g. 'data:audio/wav;base64,')
        if "," in audio_base64:
            audio_base64 = audio_base64.split(",", 1)[1]

        try:
            raw_bytes = base64.b64decode(audio_base64)
        except Exception as exc:
            raise ValueError(f"Invalid base64 audio payload: {exc}")

        if len(raw_bytes) < 500:
            raise ValueError("Recorded audio stream is empty or too short.")

        ext = f".{format_ext.lstrip('.')}"
        timestamp_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        orig_filename = f"rec_s{script_id}_{timestamp_str}{ext}"
        orig_path = ORIGINALS_DIR / orig_filename

        with open(orig_path, "wb") as f:
            f.write(raw_bytes)

        # Process and normalize
        proc_basename = f"voice_record_s{script_id}_{timestamp_str}"
        proc_result = audio_processor.process_and_normalize(
            input_file_path=str(orig_path),
            output_filename=proc_basename,
            target_format="mp3",
            normalize_loudness=True,
            trim_silence=True
        )

        if not proc_result.get("success"):
            raise RuntimeError(f"Processing recorded audio failed: {proc_result.get('error')}")

        processed_path = proc_result["file_path"]
        duration = proc_result["duration_sec"]

        val_result = audio_validator.validate_audio(
            file_path=processed_path,
            script_duration_target_sec=script.duration_target_sec
        )

        timed_segments = self._calculate_proportional_segments(script, duration)

        asset = AudioAsset(
            script_id=script.id,
            narration_method="own_voice_recording",
            file_path=processed_path,
            original_file_path=str(orig_path).replace("\\", "/"),
            format="mp3",
            duration_sec=duration,
            sample_rate=proc_result.get("sample_rate", 44100),
            channels=proc_result.get("channels", 1),
            file_size_bytes=proc_result.get("file_size_bytes", len(raw_bytes)),
            voice_engine="own_voice",
            voice_id="browser_recorder",
            speaking_speed=1.0,
            processing_status="processed",
            approval_status="pending",
            validation_results=val_result,
            timing_metadata={
                "recording_captured_at": datetime.now(timezone.utc).isoformat(),
                "script_target_duration_sec": script.duration_target_sec,
                "measured_speaking_wpm": round((script.word_count / max(0.1, duration)) * 60, 1)
            }
        )
        db.add(asset)
        db.commit()
        db.refresh(asset)

        for s in timed_segments:
            seg_row = AudioSegment(
                audio_asset_id=asset.id,
                segment_idx=s["segment_idx"],
                segment_name=s["segment_name"],
                narration_text=s["narration_text"],
                start_time_sec=s["start_time_sec"],
                end_time_sec=s["end_time_sec"],
                duration_sec=s["duration_sec"]
            )
            db.add(seg_row)

        db.commit()
        db.refresh(asset)
        return asset

    def delete_unapproved_asset(self, db: Session, asset_id: int) -> bool:
        """
        Deletes an audio asset and associated files only if unapproved.
        Approved assets are protected.
        """
        asset = db.query(AudioAsset).filter(AudioAsset.id == asset_id).first()
        if not asset:
            return False

        if asset.approval_status == "approved":
            raise ValueError(f"Audio asset #{asset_id} is marked 'approved' and cannot be deleted. Reject or change status first.")

        # Clean disk files safely
        for p in [asset.file_path, asset.original_file_path]:
            if p and os.path.exists(p):
                try:
                    os.remove(p)
                except Exception as exc:
                    logger.warning("Could not delete audio file '%s': %s", p, exc)

        # Delete child segment files if any
        for seg in asset.segments:
            if seg.file_path and os.path.exists(seg.file_path):
                try:
                    os.remove(seg.file_path)
                except Exception:
                    pass

        db.delete(asset)
        db.commit()
        return True


recording_service = RecordingService()

"""
FootyFlow AI - Audio Processing Service (Phase 5)
Handles format standardization, loudness normalization, silence trimming,
audio segment concatenation, and file preservation using FFmpeg.
"""
import os
import shutil
import logging
import subprocess
from pathlib import Path
from typing import Dict, Any, List, Optional
from backend.config import settings
from backend.services.audio_validator import audio_validator

logger = logging.getLogger("FootyFlow.AudioProcessor")

AUDIO_DIR = Path("data/audio")
ORIGINALS_DIR = AUDIO_DIR / "originals"
PROCESSED_DIR = AUDIO_DIR / "processed"
SEGMENTS_DIR = AUDIO_DIR / "segments"


class AudioProcessor:
    """
    Standardizes and processes audio files using FFmpeg.
    """

    def __init__(self, ffmpeg_binary: str = "ffmpeg"):
        self.ffmpeg_binary = ffmpeg_binary
        self._ensure_directories()

    def _ensure_directories(self):
        """Ensures persistence audio folders exist."""
        ORIGINALS_DIR.mkdir(parents=True, exist_ok=True)
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        SEGMENTS_DIR.mkdir(parents=True, exist_ok=True)

    def process_and_normalize(
        self,
        input_file_path: str,
        output_filename: str,
        target_sample_rate: int = 44100,
        target_format: str = "mp3",
        normalize_loudness: bool = True,
        trim_silence: bool = True
    ) -> Dict[str, Any]:
        """
        Standardizes format, sample rate, and audio loudness.
        Preserves original file and writes normalized copy to PROCESSED_DIR.
        """
        self._ensure_directories()
        out_path = PROCESSED_DIR / f"{output_filename}.{target_format}"

        # Build FFmpeg filter chain
        filters = []
        if trim_silence:
            # Remove leading silence and trailing silence gently
            filters.append("silenceremove=start_periods=1:start_duration=0.08:start_threshold=-50dB")
        if normalize_loudness:
            # Standard vertical short-form broadcast loudness (-16 LUFS, -1.5 dB peak)
            filters.append("loudnorm=I=-16:TP=-1.5:LRA=11")

        filter_arg = ",".join(filters) if filters else "anull"

        cmd = [
            self.ffmpeg_binary,
            "-y",
            "-i", input_file_path,
            "-af", filter_arg,
            "-ar", str(target_sample_rate),
            "-ac", "1",  # Standard mono for voiceover narration
        ]

        if target_format == "mp3":
            cmd.extend(["-c:a", "libmp3lame", "-b:a", "192k"])
        elif target_format == "wav":
            cmd.extend(["-c:a", "pcm_s16le"])

        cmd.append(str(out_path))

        try:
            subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=25)
            # Inspect output file with validator
            val_result = audio_validator.validate_audio(str(out_path))
            metadata = val_result.get("metadata", {})

            # If silenceremove stripped all frames (e.g. pure tone/silence), fallback to simple conversion
            if not metadata.get("duration_sec"):
                simple_cmd = [
                    self.ffmpeg_binary, "-y", "-i", input_file_path,
                    "-ar", str(target_sample_rate), "-ac", "1", str(out_path)
                ]
                subprocess.run(simple_cmd, capture_output=True, text=True, check=True, timeout=15)
                val_result = audio_validator.validate_audio(str(out_path))
                metadata = val_result.get("metadata", {})

            return {
                "success": True,
                "file_path": str(out_path).replace("\\", "/"),
                "format": target_format,
                "duration_sec": metadata.get("duration_sec", 0.0),
                "sample_rate": metadata.get("sample_rate", target_sample_rate),
                "channels": metadata.get("channels", 1),
                "file_size_bytes": metadata.get("file_size_bytes", os.path.getsize(out_path) if out_path.exists() else 0),
                "validation": val_result
            }
        except Exception as exc:
            logger.error("FFmpeg processing error for '%s': %s", input_file_path, exc)
            # If complex filter fails, attempt simple copy conversion
            try:
                simple_cmd = [
                    self.ffmpeg_binary, "-y", "-i", input_file_path,
                    "-ar", str(target_sample_rate), "-ac", "1", str(out_path)
                ]
                subprocess.run(simple_cmd, capture_output=True, text=True, check=True, timeout=15)
                val_result = audio_validator.validate_audio(str(out_path))
                metadata = val_result.get("metadata", {})
                return {
                    "success": True,
                    "file_path": str(out_path).replace("\\", "/"),
                    "format": target_format,
                    "duration_sec": metadata.get("duration_sec", 0.0),
                    "sample_rate": metadata.get("sample_rate", target_sample_rate),
                    "channels": metadata.get("channels", 1),
                    "file_size_bytes": metadata.get("file_size_bytes", os.path.getsize(out_path)),
                    "validation": val_result
                }
            except Exception as simple_exc:
                return {
                    "success": False,
                    "error": f"Audio processing failed: {exc} (fallback: {simple_exc})"
                }

    def concatenate_segments(
        self,
        segment_files: List[str],
        output_filename: str,
        gap_duration_sec: float = 0.15
    ) -> Dict[str, Any]:
        """
        Concatenates ordered segment audio files into a single master narration track.
        """
        self._ensure_directories()
        out_path = PROCESSED_DIR / f"{output_filename}.mp3"

        if not segment_files:
            return {"success": False, "error": "No segment audio files provided."}

        # Create concat demuxer text file
        concat_txt = SEGMENTS_DIR / f"concat_{output_filename}.txt"
        try:
            with open(concat_txt, "w", encoding="utf-8") as f:
                for seg_path in segment_files:
                    abs_p = Path(seg_path).resolve()
                    f.write(f"file '{abs_p.as_posix()}'\n")

            cmd = [
                self.ffmpeg_binary,
                "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", str(concat_txt),
                "-c:a", "libmp3lame",
                "-b:a", "192k",
                "-ar", "44100",
                "-ac", "1",
                str(out_path)
            ]
            subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=25)

            # Cleanup concat text
            if concat_txt.exists():
                concat_txt.unlink()

            val_result = audio_validator.validate_audio(str(out_path))
            meta = val_result.get("metadata", {})
            return {
                "success": True,
                "file_path": str(out_path).replace("\\", "/"),
                "duration_sec": meta.get("duration_sec", 0.0),
                "file_size_bytes": meta.get("file_size_bytes", os.path.getsize(out_path)),
                "validation": val_result
            }
        except Exception as exc:
            logger.error("FFmpeg concat error: %s", exc)
            return {"success": False, "error": str(exc)}


audio_processor = AudioProcessor()

"""
FootyFlow AI - Audio Quality Validator (Phase 5)
Automated verification of audio integrity, duration tolerances, format compatibility,
excessive silence detection, and clipping diagnostics using FFmpeg & FFprobe.
"""
import os
import json
import logging
import subprocess
from typing import Dict, Any, List, Optional

logger = logging.getLogger("FootyFlow.AudioValidator")

SUPPORTED_AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".aac", ".ogg", ".webm", ".flac"}


class AudioValidator:
    """
    Validates audio files against delivery quality standards for vertical short-form content.
    """

    def __init__(self, ffprobe_binary: str = "ffprobe", ffmpeg_binary: str = "ffmpeg"):
        self.ffprobe_binary = ffprobe_binary
        self.ffmpeg_binary = ffmpeg_binary

    def probe_audio(self, file_path: str) -> Optional[Dict[str, Any]]:
        """
        Extracts stream metadata using ffprobe.
        Returns dict with duration, sample_rate, channels, format, bitrate, or None on failure.
        """
        if not os.path.exists(file_path):
            return None

        cmd = [
            self.ffprobe_binary,
            "-v", "error",
            "-show_entries", "format=duration,size,format_name,bit_rate:stream=codec_name,sample_rate,channels",
            "-of", "json",
            file_path
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=8)
            data = json.loads(result.stdout)
            fmt = data.get("format", {})
            streams = data.get("streams", [])
            stream = streams[0] if streams else {}

            duration = float(fmt.get("duration", 0.0))
            size = int(fmt.get("size", 0))
            sample_rate = int(stream.get("sample_rate", 44100))
            channels = int(stream.get("channels", 1))
            codec = stream.get("codec_name", fmt.get("format_name", "unknown"))

            return {
                "duration_sec": round(duration, 2),
                "file_size_bytes": size,
                "sample_rate": sample_rate,
                "channels": channels,
                "codec": codec,
                "format_name": fmt.get("format_name", "")
            }
        except Exception as exc:
            logger.warning("ffprobe inspection error on %s: %s", file_path, exc)
            return None

    def detect_silence(self, file_path: str, noise_threshold_db: int = -40, min_silence_sec: float = 2.0) -> List[Dict[str, float]]:
        """
        Detects silent pauses exceeding min_silence_sec using ffmpeg silencedetect filter.
        """
        cmd = [
            self.ffmpeg_binary,
            "-i", file_path,
            "-af", f"silencedetect=noise={noise_threshold_db}dB:d={min_silence_sec}",
            "-f", "null",
            "-"
        ]
        silence_spans = []
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            lines = res.stderr.splitlines()
            current_start = None
            for line in lines:
                if "silence_start:" in line:
                    parts = line.split("silence_start:")
                    if len(parts) > 1:
                        try:
                            current_start = float(parts[1].strip().split()[0])
                        except ValueError:
                            pass
                elif "silence_end:" in line and current_start is not None:
                    parts = line.split("silence_end:")
                    if len(parts) > 1:
                        try:
                            end_val = float(parts[1].strip().split()[0])
                            silence_spans.append({
                                "start_sec": current_start,
                                "end_sec": end_val,
                                "duration_sec": round(end_val - current_start, 2)
                            })
                            current_start = None
                        except ValueError:
                            pass
        except Exception as exc:
            logger.debug("Silence detection notice: %s", exc)
        return silence_spans

    def detect_peak_volume(self, file_path: str) -> Optional[Dict[str, float]]:
        """
        Measures max volume and mean volume in dBFS via ffmpeg volumedetect.
        """
        cmd = [
            self.ffmpeg_binary,
            "-i", file_path,
            "-af", "volumedetect",
            "-f", "null",
            "-"
        ]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            max_volume = None
            mean_volume = None
            for line in res.stderr.splitlines():
                if "max_volume:" in line:
                    parts = line.split("max_volume:")
                    max_volume = float(parts[1].replace("dB", "").strip())
                elif "mean_volume:" in line:
                    parts = line.split("mean_volume:")
                    mean_volume = float(parts[1].replace("dB", "").strip())

            if max_volume is not None:
                return {"max_volume_dbfs": max_volume, "mean_volume_dbfs": mean_volume}
        except Exception as exc:
            logger.debug("Volume detection notice: %s", exc)
        return None

    def validate_audio(
        self,
        file_path: str,
        script_duration_target_sec: Optional[int] = None,
        max_file_size_mb: int = 25
    ) -> Dict[str, Any]:
        """
        Executes comprehensive validation on an audio asset.
        Returns a structured validation dictionary:
        {passed: bool, metadata: {...}, checks: {...}, warnings: [...], errors: [...]}
        """
        checks: Dict[str, bool] = {}
        warnings: List[str] = []
        errors: List[str] = []

        # 1. Existence and size
        if not os.path.exists(file_path):
            return {
                "passed": False,
                "metadata": {},
                "checks": {"file_exists": False},
                "warnings": [],
                "errors": [f"Audio file does not exist at '{file_path}'."]
            }

        size_bytes = os.path.getsize(file_path)
        checks["file_exists"] = True
        checks["non_empty"] = size_bytes > 1024
        if size_bytes < 1024:
            errors.append("Audio file is empty or too small (< 1KB).")

        max_bytes = max_file_size_mb * 1024 * 1024
        checks["size_within_limit"] = size_bytes <= max_bytes
        if size_bytes > max_bytes:
            errors.append(f"Audio file exceeds maximum size limit ({max_file_size_mb} MB).")

        # 2. Format extension check
        ext = os.path.splitext(file_path)[1].lower()
        checks["supported_format"] = ext in SUPPORTED_AUDIO_EXTENSIONS
        if ext not in SUPPORTED_AUDIO_EXTENSIONS:
            errors.append(f"Unsupported audio container format '{ext}'. Supported: {', '.join(sorted(SUPPORTED_AUDIO_EXTENSIONS))}")

        # 3. Stream Metadata via ffprobe
        probe_info = self.probe_audio(file_path)
        if not probe_info:
            # If ffprobe fails, try reading as basic file size
            errors.append("Unable to parse audio stream header. The file may be corrupt or encoded in an unsupported codec.")
            return {
                "passed": False,
                "metadata": {"file_size_bytes": size_bytes},
                "checks": checks,
                "warnings": warnings,
                "errors": errors
            }

        duration = probe_info["duration_sec"]
        checks["stream_valid"] = True
        checks["duration_positive"] = duration > 0.0

        # Duration boundaries for vertical short-form content (Shorts / Reels / TikTok)
        checks["duration_reasonable"] = 8.0 <= duration <= 120.0
        if duration < 8.0:
            warnings.append(f"Audio duration ({duration}s) is unusually short for a football narrative short.")
        elif duration > 95.0:
            warnings.append(f"Audio duration ({duration}s) exceeds standard 60-90 second vertical short format.")

        # Script alignment comparison (if provided)
        if script_duration_target_sec:
            diff = abs(duration - script_duration_target_sec)
            pct_diff = diff / script_duration_target_sec
            checks["script_duration_tolerance"] = pct_diff <= 0.40
            if pct_diff > 0.40:
                warnings.append(
                    f"Narration duration ({duration}s) differs noticeably from target script duration ({script_duration_target_sec}s). "
                    "Review pacing before final rendering."
                )
        else:
            checks["script_duration_tolerance"] = True

        # 4. Silence detection
        silences = self.detect_silence(file_path, noise_threshold_db=-40, min_silence_sec=2.2)
        checks["excessive_silence"] = len(silences) == 0
        if silences:
            total_silence = sum(s["duration_sec"] for s in silences)
            warnings.append(f"Detected {len(silences)} long pauses (> 2.2s) totaling {total_silence:.1f}s of silence. Trimming recommended.")

        # 5. Peak Volume / Clipping
        vol = self.detect_peak_volume(file_path)
        if vol:
            max_db = vol["max_volume_dbfs"]
            # 0.0 dBFS means potential clipping
            checks["no_clipping"] = max_db < -0.1
            if max_db >= -0.05:
                warnings.append("Audio reaches 0.0 dBFS peak volume, which may indicate distortion or digital clipping.")
            
            # Extremely quiet check
            if max_db < -18.0:
                warnings.append(f"Audio is very quiet (peak at {max_db} dBFS). Volume normalization recommended.")
        else:
            checks["no_clipping"] = True

        passed = len(errors) == 0

        return {
            "passed": passed,
            "metadata": probe_info,
            "checks": checks,
            "warnings": warnings,
            "errors": errors
        }


audio_validator = AudioValidator()

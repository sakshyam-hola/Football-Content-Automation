"""
FFmpeg Service & System Inspection.
Verifies FFmpeg binary presence, version, and hardware acceleration options.
"""
import shutil
import subprocess
import logging
from typing import Dict, Any
from backend.config import settings

logger = logging.getLogger("FootyFlow.FFmpeg")


class FFmpegService:
    def __init__(self, binary_path: str = settings.FFMPEG_BINARY_PATH):
        self.binary_path = binary_path

    def check_status(self) -> Dict[str, Any]:
        """Detects if FFmpeg is installed and accessible in the environment."""
        resolved = shutil.which(self.binary_path)
        if not resolved:
            return {
                "available": False,
                "binary": self.binary_path,
                "version": None,
                "message": "FFmpeg executable was not found on PATH. Install FFmpeg to enable video rendering."
            }

        try:
            result = subprocess.run(
                [self.binary_path, "-version"],
                capture_output=True,
                text=True,
                check=True,
                timeout=5
            )
            first_line = result.stdout.splitlines()[0] if result.stdout else "FFmpeg detected"
            return {
                "available": True,
                "binary_path": resolved,
                "version_info": first_line,
                "status": "ready"
            }
        except Exception as exc:
            return {
                "available": False,
                "binary_path": resolved,
                "error": str(exc),
                "status": "error"
            }


ffmpeg_service = FFmpegService()

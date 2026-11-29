"""
FootyFlow AI - Subtitle Generation & Styling Engine (Phase 6)
Generates high-contrast vertical short-form subtitles in SRT and ASS formats.
Features natural 3-5 word phrase chunking, vertical safe-zone positioning (avoiding TikTok/Reels UI),
and configurable outline/color presets.
"""
import os
import re
import math
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger("FootyFlow.SubtitleService")


class SubtitleService:
    """
    Produces synchronized subtitle files (.srt and .ass) from storyboard scenes.
    """

    def __init__(self, output_dir: Optional[str] = None):
        self.output_dir = output_dir or os.path.join("data", "visuals", "subtitles")
        os.makedirs(self.output_dir, exist_ok=True)

    def generate_subtitles(
        self,
        project_id: int,
        scenes: List[Dict[str, Any]],
        words_per_phrase: int = 4,
        style_preset: str = "bold_yellow_stroke"
    ) -> Dict[str, Any]:
        """
        Creates both .srt and .ass subtitle files for a given set of scenes.
        Returns paths and parsed caption cue list with timing method metadata.
        """
        caption_cues = []
        cue_idx = 1

        for scene in scenes:
            text = scene.get("subtitle_text") or scene.get("narration_text") or ""
            start_t = float(scene.get("start_time_sec", 0.0))
            end_t = float(scene.get("end_time_sec", start_t + 5.0))
            scene_dur = max(0.5, end_t - start_t)

            words = text.strip().split()
            if not words:
                continue

            # Split into natural phrases of 3-5 words
            chunks = []
            for i in range(0, len(words), words_per_phrase):
                chunks.append(" ".join(words[i:i + words_per_phrase]))

            # Distribute time evenly across chunks within this scene segment
            chunk_duration = scene_dur / max(1, len(chunks))

            for c_idx, phrase in enumerate(chunks):
                c_start = start_t + (c_idx * chunk_duration)
                c_end = min(end_t, c_start + chunk_duration)
                caption_cues.append({
                    "index": cue_idx,
                    "scene_order": scene.get("scene_order", 1),
                    "start_time": round(c_start, 2),
                    "end_time": round(c_end, 2),
                    "duration": round(c_end - c_start, 2),
                    "text": phrase,
                    "timing_method": "estimated_segment_distribution"
                })
                cue_idx += 1

        srt_path = os.path.join(self.output_dir, f"project_{project_id}.srt")
        ass_path = os.path.join(self.output_dir, f"project_{project_id}.ass")

        self._write_srt(caption_cues, srt_path)
        self._write_ass(caption_cues, ass_path, style_preset=style_preset)

        return {
            "srt_path": srt_path,
            "ass_path": ass_path,
            "total_cues": len(caption_cues),
            "timing_method": "estimated_segment_distribution",
            "cues": caption_cues
        }

    def _format_srt_time(self, seconds: float) -> str:
        """Converts float seconds to 00:00:00,000 format."""
        hrs = int(seconds // 3600)
        mins = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds - int(seconds)) * 1000)
        return f"{hrs:02d}:{mins:02d}:{secs:02d},{millis:03d}"

    def _format_ass_time(self, seconds: float) -> str:
        """Converts float seconds to 0:00:00.00 format."""
        hrs = int(seconds // 3600)
        mins = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        centis = int((seconds - int(seconds)) * 100)
        return f"{hrs:d}:{mins:02d}:{secs:02d}.{centis:02d}"

    def _write_srt(self, cues: List[Dict[str, Any]], out_path: str):
        """Writes standard SRT file."""
        lines = []
        for cue in cues:
            lines.append(str(cue["index"]))
            lines.append(f"{self._format_srt_time(cue['start_time'])} --> {self._format_srt_time(cue['end_time'])}")
            lines.append(cue["text"])
            lines.append("")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

    def _write_ass(self, cues: List[Dict[str, Any]], out_path: str, style_preset: str = "bold_yellow_stroke"):
        """
        Writes Advanced SubStation Alpha (.ass) format with high-contrast vertical safe styling.
        Positions captions at MarginV=340 to stay clear of TikTok/Reels UI bars.
        """
        # ASS color format is &HAABBGGRR
        # Bold Yellow: &H0000FFFF (Yellow fill), &H00000000 (Black outline)
        primary_color = "&H0000FFFF" if "yellow" in style_preset else "&H00FFFFFF"
        outline_color = "&H00000000"

        header = f"""[Script Info]
Title: FootyFlow AI Vertical Subtitles
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.601
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,64,{primary_color},&H000000FF,{outline_color},&H80000000,-1,0,0,0,100,100,1,0,1,6,2,2,70,70,340,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
        dialogue_lines = []
        for cue in cues:
            start_str = self._format_ass_time(cue["start_time"])
            end_str = self._format_ass_time(cue["end_time"])
            escaped_text = cue["text"].replace("\n", "\\N")
            dialogue_lines.append(f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{escaped_text}")

        with open(out_path, "w", encoding="utf-8") as f:
            f.write(header + "\n".join(dialogue_lines) + "\n")

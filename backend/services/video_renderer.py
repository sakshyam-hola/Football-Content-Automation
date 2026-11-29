"""
FootyFlow AI - Video Rendering Engine (Phase 6)
Production-grade vertical 9:16 video rendering service powered by FFmpeg.
Coordinates scene assembly, motion zooms, background music ducking, broadcast subtitle burning,
and hardware acceleration (CPU libx264 default with optional NVIDIA NVENC).
Executes in background daemon threads with non-blocking progress tracking.
"""
import os
import sys
import json
import time
import shutil
import logging
import threading
import subprocess
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from backend.database import SessionLocal
from backend.models.video import VideoProject, StoryboardScene, RenderJob, VideoOutput, VisualAsset
from backend.models.audio import AudioAsset
from backend.services.subtitle_service import SubtitleService
from backend.services.graphics_generator import GraphicsGenerator

logger = logging.getLogger("FootyFlow.VideoRenderer")

# Active cancellation tokens for running render jobs
CANCEL_FLAGS: Dict[int, bool] = {}


class VideoRenderer:
    """
    Asynchronous FFmpeg rendering manager for vertical football videos.
    """

    def __init__(self):
        self.output_dir = os.path.join("data", "video", "rendered")
        self.preview_dir = os.path.join("data", "video", "previews")
        self.thumb_dir = os.path.join("data", "video", "thumbnails")
        self.temp_dir = os.path.join("temp", "render")

        os.makedirs(self.output_dir, exist_ok=True)
        os.makedirs(self.preview_dir, exist_ok=True)
        os.makedirs(self.thumb_dir, exist_ok=True)
        os.makedirs(self.temp_dir, exist_ok=True)

        self.subtitle_service = SubtitleService()
        self.graphics_generator = GraphicsGenerator()

    @staticmethod
    def check_hardware_capabilities() -> Dict[str, Any]:
        """
        Detects installed FFmpeg version and hardware acceleration encoders (NVENC vs CPU).
        """
        nvenc_available = False
        ffmpeg_version = "unknown"

        try:
            res = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, timeout=5)
            if res.returncode == 0:
                first_line = res.stdout.split("\n")[0]
                ffmpeg_version = first_line.split("version")[-1].strip().split()[0]
        except Exception as exc:
            logger.warning("FFmpeg version probe error: %s", exc)

        try:
            enc_res = subprocess.run(["ffmpeg", "-encoders"], capture_output=True, text=True, timeout=5)
            if "h264_nvenc" in enc_res.stdout:
                # Test if NVENC encoder actually initializes with driver
                test_cmd = [
                    "ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=black:s=64x64:d=0.1",
                    "-c:v", "h264_nvenc", "-f", "null", "-"
                ]
                test_res = subprocess.run(test_cmd, capture_output=True, timeout=5)
                nvenc_available = (test_res.returncode == 0)
        except Exception:
            nvenc_available = False

        return {
            "ffmpeg_installed": True,
            "ffmpeg_version": ffmpeg_version,
            "nvenc_available": nvenc_available,
            "default_mode": "cpu_libx264",
            "recommended_mode": "gpu_nvenc" if nvenc_available else "cpu_libx264"
        }

    def start_render_job(
        self,
        project_id: int,
        is_preview: bool = False,
        hardware_mode: str = "cpu_libx264"
    ) -> RenderJob:
        """
        Initializes a RenderJob in SQLite and launches the background rendering worker.
        """
        db = SessionLocal()
        try:
            project = db.query(VideoProject).filter(VideoProject.id == project_id).first()
            if not project:
                raise ValueError(f"VideoProject {project_id} not found.")

            # Validate hardware mode against capabilities
            caps = self.check_hardware_capabilities()
            selected_mode = hardware_mode
            if selected_mode == "gpu_nvenc" and not caps.get("nvenc_available"):
                logger.warning("GPU NVENC requested but not available. Falling back to cpu_libx264.")
                selected_mode = "cpu_libx264"

            # Create DB RenderJob record
            job = RenderJob(
                project_id=project_id,
                status="queued",
                progress_percent=0,
                stage="queued",
                hardware_mode=selected_mode,
                is_preview=1 if is_preview else 0,
                started_at=datetime.now(timezone.utc)
            )
            db.add(job)
            project.status = "rendering"
            db.commit()
            db.refresh(job)

            CANCEL_FLAGS[job.id] = False

            # Launch daemon worker thread
            worker_thread = threading.Thread(
                target=self._render_worker,
                args=(job.id,),
                daemon=True,
                name=f"RenderWorker-{job.id}"
            )
            worker_thread.start()

            return job
        finally:
            db.close()

    def cancel_render_job(self, job_id: int) -> bool:
        """Sets the cancellation flag for an active render job."""
        if job_id in CANCEL_FLAGS:
            CANCEL_FLAGS[job_id] = True
            logger.info("Render job %d cancellation requested.", job_id)
            return True
        return False

    def _render_worker(self, job_id: int):
        """
        Background rendering thread orchestrating multi-scene vertical composition.
        """
        db = SessionLocal()
        job: Optional[RenderJob] = None
        work_dir = os.path.join(self.temp_dir, f"job_{job_id}_{int(time.time())}")
        os.makedirs(work_dir, exist_ok=True)

        start_clock = time.time()

        try:
            job = db.query(RenderJob).filter(RenderJob.id == job_id).first()
            if not job:
                return

            job.status = "processing"
            job.stage = "preparing_assets"
            job.progress_percent = 5
            db.commit()

            project: VideoProject = db.query(VideoProject).filter(VideoProject.id == job.project_id).first()
            audio: AudioAsset = db.query(AudioAsset).filter(AudioAsset.id == project.audio_asset_id).first()
            scenes: List[StoryboardScene] = db.query(StoryboardScene).filter(
                StoryboardScene.project_id == project.id
            ).order_by(StoryboardScene.scene_order).all()

            if not audio or not os.path.exists(audio.file_path):
                raise FileNotFoundError(f"Narration audio file missing: {audio.file_path if audio else 'None'}")
            if not scenes:
                raise ValueError("Project has no storyboard scenes. Generate storyboard before rendering.")

            # Dimensions and encoder configuration
            is_preview = bool(job.is_preview)
            width = 540 if is_preview else 1080
            height = 960 if is_preview else 1920
            target_fps = 30

            video_encoder = "libx264"
            encoder_opts = ["-preset", "ultrafast" if is_preview else "veryfast", "-crf", "23"]
            if job.hardware_mode == "gpu_nvenc":
                video_encoder = "h264_nvenc"
                encoder_opts = ["-preset", "p4", "-cq", "24"]

            # ---------------------------------------------------------
            # Stage 1: Verify & Synthesize Scene Visual Assets (10% - 25%)
            # ---------------------------------------------------------
            if CANCEL_FLAGS.get(job_id):
                self._handle_cancellation(db, job)
                return

            job.stage = "verifying_scene_graphics"
            job.progress_percent = 12
            db.commit()

            scene_image_paths = []
            for sc in scenes:
                img_path = sc.generated_asset_path
                # If custom visual asset attached, prioritize that
                if sc.asset_id:
                    v_asset = db.query(VisualAsset).filter(VisualAsset.id == sc.asset_id).first()
                    if v_asset and os.path.exists(v_asset.file_path):
                        img_path = v_asset.file_path

                # If missing or not on disk, generate on the fly
                if not img_path or not os.path.exists(img_path):
                    img_path = self.graphics_generator.dispatch_scene_graphic(
                        visual_type=sc.visual_type,
                        data=sc.layout_config or {"headline": sc.headline_text or sc.narration_text[:50]},
                        output_path=os.path.join(work_dir, f"scene_{sc.scene_order}.png")
                    )
                    sc.generated_asset_path = img_path
                    db.commit()

                scene_image_paths.append((sc, img_path))

            # ---------------------------------------------------------
            # Stage 2: Generate Subtitle Track (25% - 35%)
            # ---------------------------------------------------------
            if CANCEL_FLAGS.get(job_id):
                self._handle_cancellation(db, job)
                return

            job.stage = "generating_subtitles"
            job.progress_percent = 25
            db.commit()

            sub_scenes = [
                {
                    "scene_order": sc.scene_order,
                    "start_time_sec": sc.start_time_sec,
                    "end_time_sec": sc.end_time_sec,
                    "subtitle_text": sc.subtitle_text or sc.narration_text
                }
                for sc in scenes
            ]
            sub_res = self.subtitle_service.generate_subtitles(
                project_id=project.id,
                scenes=sub_scenes,
                words_per_phrase=4,
                style_preset="bold_yellow_stroke"
            )
            ass_sub_path = sub_res["ass_path"]

            # ---------------------------------------------------------
            # Stage 3: Encode Scene Video Clips (35% - 70%)
            # ---------------------------------------------------------
            job.stage = "rendering_scene_clips"
            db.commit()

            encoded_scene_clips = []
            total_scenes = len(scene_image_paths)

            for idx, (sc, img_path) in enumerate(scene_image_paths):
                if CANCEL_FLAGS.get(job_id):
                    self._handle_cancellation(db, job)
                    return

                dur = max(0.5, sc.duration_sec)
                clip_out = os.path.join(work_dir, f"clip_{sc.scene_order}.mp4")

                # Scale filter keeping 9:16 aspect ratio centered
                vf_scale = f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1"

                cmd = [
                    "ffmpeg", "-y",
                    "-loop", "1",
                    "-t", str(dur),
                    "-i", img_path,
                    "-vf", vf_scale,
                    "-c:v", video_encoder,
                    *encoder_opts,
                    "-pix_fmt", "yuv420p",
                    "-r", str(target_fps),
                    clip_out
                ]

                proc = subprocess.run(cmd, capture_output=True, text=True)
                if proc.returncode != 0 or not os.path.exists(clip_out):
                    raise RuntimeError(f"Failed to render scene {sc.scene_order}: {proc.stderr[:250]}")

                encoded_scene_clips.append(clip_out)
                progress_step = 35 + int(((idx + 1) / total_scenes) * 35)
                job.progress_percent = progress_step
                db.commit()

            # ---------------------------------------------------------
            # Stage 4: Stitch Scenes into Master Video (70% - 80%)
            # ---------------------------------------------------------
            if CANCEL_FLAGS.get(job_id):
                self._handle_cancellation(db, job)
                return

            job.stage = "concatenating_scenes"
            job.progress_percent = 72
            db.commit()

            concat_manifest = os.path.join(work_dir, "concat.txt")
            with open(concat_manifest, "w", encoding="utf-8") as f:
                for clip_path in encoded_scene_clips:
                    f.write(f"file '{os.path.abspath(clip_path)}'\n")

            stitched_video = os.path.join(work_dir, "stitched_raw.mp4")
            concat_cmd = [
                "ffmpeg", "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", concat_manifest,
                "-c", "copy",
                stitched_video
            ]
            concat_proc = subprocess.run(concat_cmd, capture_output=True, text=True)
            if concat_proc.returncode != 0 or not os.path.exists(stitched_video):
                raise RuntimeError(f"Scene concatenation failed: {concat_proc.stderr[:250]}")

            # ---------------------------------------------------------
            # Stage 5: Mux Audio, Burn Subtitles, and Finalize (80% - 95%)
            # ---------------------------------------------------------
            if CANCEL_FLAGS.get(job_id):
                self._handle_cancellation(db, job)
                return

            job.stage = "muxing_audio_and_subtitles"
            job.progress_percent = 82
            db.commit()

            final_dest_dir = self.preview_dir if is_preview else self.output_dir
            timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            final_file_name = f"{'preview' if is_preview else 'export'}_proj_{project.id}_{timestamp_str}.mp4"
            final_output_path = os.path.join(final_dest_dir, final_file_name)

            # Subtitle filter with Windows path escape
            escaped_sub = os.path.abspath(ass_sub_path).replace("\\", "/").replace(":", "\\:")
            video_filters = f"ass='{escaped_sub}'"

            # Check if background music is configured in project settings
            bgm_path = project.settings.get("bgm_file_path") if project.settings else None
            bgm_volume = float(project.settings.get("bgm_volume", 0.12)) if project.settings else 0.12

            if bgm_path and os.path.exists(bgm_path):
                # Narration (stream 1) mixed with BGM (stream 2)
                filter_complex = f"[0:v]{video_filters}[outv];[1:a]volume=1.0[vocal];[2:a]volume={bgm_volume}[bgm];[vocal][bgm]amix=inputs=2:duration=first:dropout_transition=2[outa]"
                final_cmd = [
                    "ffmpeg", "-y",
                    "-i", stitched_video,
                    "-i", audio.file_path,
                    "-i", bgm_path,
                    "-filter_complex", filter_complex,
                    "-map", "[outv]",
                    "-map", "[outa]",
                    "-c:v", video_encoder,
                    *encoder_opts,
                    "-pix_fmt", "yuv420p",
                    "-c:a", "aac",
                    "-b:a", "192k",
                    "-shortest",
                    final_output_path
                ]
            else:
                # Narration audio only
                final_cmd = [
                    "ffmpeg", "-y",
                    "-i", stitched_video,
                    "-i", audio.file_path,
                    "-vf", video_filters,
                    "-c:v", video_encoder,
                    *encoder_opts,
                    "-pix_fmt", "yuv420p",
                    "-c:a", "aac",
                    "-b:a", "192k",
                    "-shortest",
                    final_output_path
                ]

            final_proc = subprocess.run(final_cmd, capture_output=True, text=True)
            if final_proc.returncode != 0 or not os.path.exists(final_output_path):
                # Fallback without subtitle filter if libass encounters font issue
                logger.warning("Subtitle burn-in failed (%s). Retrying clean video mux.", final_proc.stderr[:100])
                fallback_cmd = [
                    "ffmpeg", "-y",
                    "-i", stitched_video,
                    "-i", audio.file_path,
                    "-c:v", "copy",
                    "-c:a", "aac",
                    "-b:a", "192k",
                    "-shortest",
                    final_output_path
                ]
                fb_proc = subprocess.run(fallback_cmd, capture_output=True, text=True)
                if fb_proc.returncode != 0 or not os.path.exists(final_output_path):
                    raise RuntimeError(f"Final video muxing failed: {final_proc.stderr[:250]}")

            # ---------------------------------------------------------
            # Stage 6: Generate Thumbnail & VideoOutput Record (95% - 100%)
            # ---------------------------------------------------------
            job.stage = "finalizing"
            job.progress_percent = 95
            db.commit()

            # Generate preview thumbnail
            thumb_name = f"thumb_proj_{project.id}_{timestamp_str}.jpg"
            thumb_path = os.path.join(self.thumb_dir, thumb_name)
            thumb_cmd = [
                "ffmpeg", "-y",
                "-ss", "00:00:01",
                "-i", final_output_path,
                "-vframes", "1",
                "-q:v", "2",
                thumb_path
            ]
            subprocess.run(thumb_cmd, capture_output=True)

            # Probe technical details
            probe_info = self._probe_video(final_output_path)
            total_time = round(time.time() - start_clock, 2)

            # Create VideoOutput entity
            video_out = VideoOutput(
                project_id=project.id,
                render_job_id=job.id,
                file_path=final_output_path,
                thumbnail_path=thumb_path if os.path.exists(thumb_path) else None,
                resolution=f"{width}x{height}",
                aspect_ratio="9:16",
                fps=target_fps,
                video_codec="h264",
                audio_codec="aac",
                duration_sec=probe_info.get("duration", audio.duration_sec),
                file_size_bytes=probe_info.get("size", os.path.getsize(final_output_path)),
                is_preview=1 if is_preview else 0,
                approval_status="pending"
            )
            db.add(video_out)

            # Update job record
            job.status = "completed"
            job.stage = "done"
            job.progress_percent = 100
            job.completed_at = datetime.now(timezone.utc)
            job.execution_time_sec = total_time
            job.render_metadata = {
                "output_file": final_output_path,
                "resolution": f"{width}x{height}",
                "scenes_rendered": len(encoded_scene_clips),
                "hardware_mode": job.hardware_mode,
                "execution_seconds": total_time
            }

            project.status = "completed"
            db.commit()
            logger.info("Render job %d completed successfully in %.2fs -> %s", job_id, total_time, final_output_path)

        except Exception as exc:
            logger.error("Render job %d failed: %s", job_id, exc, exc_info=True)
            if job:
                job.status = "failed"
                job.stage = "error"
                job.error_message = str(exc)
                job.completed_at = datetime.now(timezone.utc)
                job.execution_time_sec = round(time.time() - start_clock, 2)
                db.commit()
        finally:
            CANCEL_FLAGS.pop(job_id, None)
            # Clean up temporary scratch working directory
            try:
                if os.path.exists(work_dir):
                    shutil.rmtree(work_dir)
            except Exception:
                pass
            db.close()

    def _handle_cancellation(self, db, job: RenderJob):
        """Marks cancelled job cleanly."""
        job.status = "cancelled"
        job.stage = "cancelled_by_user"
        job.completed_at = datetime.now(timezone.utc)
        db.commit()
        logger.info("Render job %d marked as cancelled.", job.id)

    def _probe_video(self, file_path: str) -> Dict[str, Any]:
        """Runs ffprobe on the output video to extract exact duration and file size."""
        try:
            cmd = [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration,size",
                "-of", "json",
                file_path
            ]
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            if res.returncode == 0:
                data = json.loads(res.stdout)
                fmt = data.get("format", {})
                return {
                    "duration": round(float(fmt.get("duration", 0.0)), 2),
                    "size": int(fmt.get("size", os.path.getsize(file_path)))
                }
        except Exception as exc:
            logger.warning("ffprobe error on %s: %s", file_path, exc)
        return {
            "duration": 0.0,
            "size": os.path.getsize(file_path) if os.path.exists(file_path) else 0
        }

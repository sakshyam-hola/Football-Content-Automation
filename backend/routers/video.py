"""
FootyFlow AI - Visual & Video Production API Router (Phase 6)
REST endpoints for video projects, storyboard scenes, visual assets,
asynchronous render jobs, streaming output playback, and style templates.
"""
import os
import shutil
import logging
from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.script import Script
from backend.models.audio import AudioAsset
from backend.models.video import (
    VideoProject,
    StoryboardScene,
    VisualAsset,
    RenderJob,
    VideoOutput,
    VideoTemplate
)
from backend.schemas.video import (
    VideoProjectCreate,
    VideoProjectUpdate,
    VideoProjectResponse,
    StoryboardSceneResponse,
    StoryboardSceneUpdate,
    VisualAssetResponse,
    VisualAssetUpdate,
    RenderJobCreate,
    RenderJobResponse,
    VideoOutputResponse,
    VideoApprovalUpdate,
    VideoTemplateResponse,
    VideoTemplateUpdate
)
from backend.services.storyboard_service import StoryboardService
from backend.services.video_renderer import VideoRenderer
from backend.agents import video_production_agent

logger = logging.getLogger("FootyFlow.VideoRouter")

router = APIRouter(prefix="/api/v1/video", tags=["Video Production"])

storyboard_service = StoryboardService()
video_renderer = VideoRenderer()

UPLOAD_DIR = os.path.join("data", "visuals", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


def _seed_default_templates(db: Session):
    """Seeds default 3 templates if table is empty."""
    if db.query(VideoTemplate).count() == 0:
        defaults = [
            VideoTemplate(
                template_key="documentary",
                name="Football Documentary",
                description="Cinematic storytelling with dramatic opening headlines, career milestones, and smooth narrative pacing.",
                category="storytelling",
                style_config={
                    "primary_accent": "#00FF87",
                    "card_bg": "#161B22",
                    "font_family": "Segoe UI",
                    "transition_default": "fade",
                    "motion_zoom": "ken_burns_zoom_in",
                    "subtitle_preset": "bold_yellow_stroke"
                },
                is_default=1
            ),
            VideoTemplate(
                template_key="statistics",
                name="Football Statistics & Records",
                description="Data-dense presentation featuring high-contrast stat cards, head-to-head metrics, and record tracking.",
                category="analytics",
                style_config={
                    "primary_accent": "#F39C12",
                    "card_bg": "#12161D",
                    "font_family": "Arial",
                    "transition_default": "slide_up",
                    "motion_zoom": "ken_burns_zoom_out",
                    "subtitle_preset": "bold_yellow_stroke"
                },
                is_default=0
            ),
            VideoTemplate(
                template_key="tactical_analysis",
                name="Tactical Pitch Analysis",
                description="Tactical masterclass visuals including 2D top-down pitch boards, player movement markers, and team shapes.",
                category="tactics",
                style_config={
                    "primary_accent": "#38EF7D",
                    "card_bg": "#0D1117",
                    "font_family": "Calibri",
                    "transition_default": "wipe_left",
                    "motion_zoom": "pan_left",
                    "subtitle_preset": "bold_yellow_stroke"
                },
                is_default=0
            )
        ]
        db.add_all(defaults)
        db.commit()


# ---------------------------------------------------------
# Video Templates Endpoints
# ---------------------------------------------------------

@router.get("/templates", response_model=List[VideoTemplateResponse])
def list_video_templates(db: Session = Depends(get_db)):
    """Lists all available video style templates, seeding defaults if empty."""
    _seed_default_templates(db)
    return db.query(VideoTemplate).filter(VideoTemplate.is_active == 1).all()


@router.patch("/templates/{template_id}", response_model=VideoTemplateResponse)
def update_video_template(template_id: int, req: VideoTemplateUpdate, db: Session = Depends(get_db)):
    """Updates video template style settings."""
    tmpl = db.query(VideoTemplate).filter(VideoTemplate.id == template_id).first()
    if not tmpl:
        raise HTTPException(status_code=404, detail="Template not found")
    if req.name is not None:
        tmpl.name = req.name
    if req.description is not None:
        tmpl.description = req.description
    if req.style_config is not None:
        tmpl.style_config = req.style_config
    if req.is_default is not None:
        tmpl.is_default = req.is_default
    db.commit()
    db.refresh(tmpl)
    return tmpl


# ---------------------------------------------------------
# Hardware Diagnostics Endpoint
# ---------------------------------------------------------

@router.get("/hardware")
def get_hardware_status():
    """Returns detected hardware acceleration (NVENC) and FFmpeg version."""
    return VideoRenderer.check_hardware_capabilities()


# ---------------------------------------------------------
# Video Projects Endpoints
# ---------------------------------------------------------

@router.post("/projects", response_model=VideoProjectResponse)
def create_video_project(req: VideoProjectCreate, db: Session = Depends(get_db)):
    """
    Creates a new vertical video project.
    Strictly verifies that both Script and AudioAsset are marked 'approved'.
    Automatically plans and synthesizes initial storyboard scenes.
    """
    _seed_default_templates(db)

    # Validate Script
    script = db.query(Script).filter(Script.id == req.script_id).first()
    if not script:
        raise HTTPException(status_code=404, detail=f"Script #{req.script_id} not found.")
    if script.approval_status != "approved":
        raise HTTPException(
            status_code=400,
            detail=f"Script #{req.script_id} is '{script.approval_status}'. Only approved scripts can proceed to video production."
        )

    # Validate AudioAsset
    audio = db.query(AudioAsset).filter(AudioAsset.id == req.audio_asset_id).first()
    if not audio:
        raise HTTPException(status_code=404, detail=f"Audio asset #{req.audio_asset_id} not found.")
    if audio.approval_status != "approved":
        raise HTTPException(
            status_code=400,
            detail=f"Audio asset #{req.audio_asset_id} is '{audio.approval_status}'. Only approved audio assets can proceed to video production."
        )

    # Delegate creation to VideoProductionAgent
    agent_result = video_production_agent.execute({
        "action": "create_project",
        "script_id": req.script_id,
        "audio_asset_id": req.audio_asset_id,
        "template_key": req.template_key or "documentary",
        "title": req.title,
        "settings": req.settings
    })

    if agent_result.status.value == "error":
        raise HTTPException(status_code=400, detail=agent_result.message)

    project_id = agent_result.data["project_id"]
    project = db.query(VideoProject).filter(VideoProject.id == project_id).first()
    return project


@router.get("/projects", response_model=List[VideoProjectResponse])
def list_video_projects(
    script_id: Optional[int] = None,
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Lists video projects with optional filtering."""
    query = db.query(VideoProject)
    if script_id:
        query = query.filter(VideoProject.script_id == script_id)
    if status_filter:
        query = query.filter(VideoProject.status == status_filter)
    return query.order_by(VideoProject.id.desc()).all()


@router.get("/projects/{project_id}", response_model=VideoProjectResponse)
def get_video_project(project_id: int, db: Session = Depends(get_db)):
    """Retrieves full project details including storyboard scenes."""
    project = db.query(VideoProject).filter(VideoProject.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Video project not found.")
    return project


@router.patch("/projects/{project_id}", response_model=VideoProjectResponse)
def update_video_project(project_id: int, req: VideoProjectUpdate, db: Session = Depends(get_db)):
    """Updates video project settings, title, or approval."""
    project = db.query(VideoProject).filter(VideoProject.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Video project not found.")

    if req.title is not None:
        project.title = req.title
    if req.template_id is not None:
        project.template_id = req.template_id
    if req.status is not None:
        project.status = req.status
    if req.approval_status is not None:
        project.approval_status = req.approval_status
    if req.approval_notes is not None:
        project.approval_notes = req.approval_notes
    if req.settings is not None:
        project.settings = {**(project.settings or {}), **req.settings}

    db.commit()
    db.refresh(project)
    return project


@router.delete("/projects/{project_id}")
def delete_video_project(project_id: int, db: Session = Depends(get_db)):
    """Deletes a video project (prevented if approval_status == 'approved')."""
    project = db.query(VideoProject).filter(VideoProject.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Video project not found.")

    if project.approval_status == "approved":
        raise HTTPException(
            status_code=400,
            detail="Cannot delete an approved video project. Demote approval status to 'pending' or 'rejected' first."
        )

    db.delete(project)
    db.commit()
    return {"message": f"Video project #{project_id} deleted successfully."}


# ---------------------------------------------------------
# Storyboard Scenes Endpoints
# ---------------------------------------------------------

@router.get("/projects/{project_id}/storyboard", response_model=List[StoryboardSceneResponse])
def get_project_storyboard(project_id: int, db: Session = Depends(get_db)):
    """Retrieves all storyboard scenes for a project in playback sequence order."""
    project = db.query(VideoProject).filter(VideoProject.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Video project not found.")
    return db.query(StoryboardScene).filter(StoryboardScene.project_id == project_id).order_by(StoryboardScene.scene_order).all()


@router.post("/projects/{project_id}/storyboard", response_model=List[StoryboardSceneResponse])
def regenerate_project_storyboard(project_id: int, db: Session = Depends(get_db)):
    """Re-runs the visual planning engine to regenerate all storyboard scenes and graphics."""
    project = db.query(VideoProject).filter(VideoProject.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Video project not found.")

    scenes = storyboard_service.generate_storyboard(db, project, project.template)
    return scenes


@router.patch("/scenes/{scene_id}", response_model=StoryboardSceneResponse)
def update_storyboard_scene(scene_id: int, req: StoryboardSceneUpdate, db: Session = Depends(get_db)):
    """Updates a single storyboard scene's visual type, text, transition, or attached asset."""
    scene = db.query(StoryboardScene).filter(StoryboardScene.id == scene_id).first()
    if not scene:
        raise HTTPException(status_code=404, detail="Storyboard scene not found.")

    if req.visual_description is not None:
        scene.visual_description = req.visual_description
    if req.visual_type is not None:
        scene.visual_type = req.visual_type
    if req.suggested_animation is not None:
        scene.suggested_animation = req.suggested_animation
    if req.transition_type is not None:
        scene.transition_type = req.transition_type
    if req.subtitle_text is not None:
        scene.subtitle_text = req.subtitle_text
    if req.headline_text is not None:
        scene.headline_text = req.headline_text
    if req.asset_id is not None:
        scene.asset_id = req.asset_id
    if req.layout_config is not None:
        scene.layout_config = req.layout_config
    if req.start_time_sec is not None:
        scene.start_time_sec = req.start_time_sec
    if req.end_time_sec is not None:
        scene.end_time_sec = req.end_time_sec
        scene.duration_sec = round(scene.end_time_sec - scene.start_time_sec, 2)

    db.commit()
    db.refresh(scene)
    return scene


# ---------------------------------------------------------
# Visual Assets & Uploads Endpoints
# ---------------------------------------------------------

@router.post("/assets/upload", response_model=VisualAssetResponse)
def upload_visual_asset(
    file: UploadFile = File(...),
    title: str = Form(...),
    asset_type: str = Form("image"),
    source_type: str = Form("creator_upload"),
    license_type: str = Form("creator_owned"),
    attribution: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    """
    Uploads a creator-owned or licensed visual/audio asset with copyright provenance.
    Enforces policy warning if license is unverified.
    """
    ext = os.path.splitext(file.filename)[1].lower()
    allowed_exts = [".png", ".jpg", ".jpeg", ".webp", ".mp4", ".mp3", ".wav"]
    if ext not in allowed_exts:
        raise HTTPException(status_code=400, detail=f"Unsupported format '{ext}'. Allowed: {allowed_exts}")

    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    clean_name = f"upload_{timestamp_str}_{os.path.basename(file.filename)}"
    dest_path = os.path.join(UPLOAD_DIR, clean_name)

    with open(dest_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    file_size = os.path.getsize(dest_path)

    # Policy Warning if license unverified
    policy_warnings = []
    ver_status = "verified"
    if license_type in ("license_unverified", "unknown"):
        ver_status = "license_unverified"
        policy_warnings.append({
            "category": "copyright_risk",
            "severity": "high",
            "title": "Unverified Asset License",
            "guidance": "Asset license is unverified. Verify commercial publishing rights before using in exported videos."
        })

    asset = VisualAsset(
        title=title,
        asset_type=asset_type,
        file_path=dest_path,
        mime_type=file.content_type or f"image/{ext.replace('.', '')}",
        file_size_bytes=file_size,
        source_type=source_type,
        license_type=license_type,
        attribution=attribution,
        verification_status=ver_status,
        policy_warnings=policy_warnings
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset


@router.get("/assets", response_model=List[VisualAssetResponse])
def list_visual_assets(
    asset_type: Optional[str] = None,
    verification_status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Lists catalogued visual assets with type and verification filtering."""
    q = db.query(VisualAsset)
    if asset_type:
        q = q.filter(VisualAsset.asset_type == asset_type)
    if verification_status:
        q = q.filter(VisualAsset.verification_status == verification_status)
    return q.order_by(VisualAsset.id.desc()).all()


@router.get("/assets/{asset_id}", response_model=VisualAssetResponse)
def get_visual_asset(asset_id: int, db: Session = Depends(get_db)):
    """Retrieves visual asset metadata and license details."""
    asset = db.query(VisualAsset).filter(VisualAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Visual asset not found.")
    return asset


@router.patch("/assets/{asset_id}", response_model=VisualAssetResponse)
def update_visual_asset(asset_id: int, req: VisualAssetUpdate, db: Session = Depends(get_db)):
    """Updates licensing or verification status of an asset."""
    asset = db.query(VisualAsset).filter(VisualAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Visual asset not found.")

    if req.title is not None:
        asset.title = req.title
    if req.license_type is not None:
        asset.license_type = req.license_type
    if req.attribution is not None:
        asset.attribution = req.attribution
    if req.verification_status is not None:
        asset.verification_status = req.verification_status
    if req.policy_warnings is not None:
        asset.policy_warnings = req.policy_warnings
    if req.tags is not None:
        asset.tags = req.tags

    db.commit()
    db.refresh(asset)
    return asset


@router.delete("/assets/{asset_id}")
def delete_visual_asset(asset_id: int, db: Session = Depends(get_db)):
    """Deletes a visual asset record and file."""
    asset = db.query(VisualAsset).filter(VisualAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Visual asset not found.")

    if os.path.exists(asset.file_path):
        try:
            os.remove(asset.file_path)
        except Exception:
            pass

    db.delete(asset)
    db.commit()
    return {"message": f"Asset #{asset_id} deleted successfully."}


# ---------------------------------------------------------
# Rendering Endpoints
# ---------------------------------------------------------

@router.post("/projects/{project_id}/render", response_model=RenderJobResponse)
def trigger_render_job(project_id: int, req: RenderJobCreate, db: Session = Depends(get_db)):
    """
    Submits a background rendering job for a video project.
    Can render preview (540x960) or final master (1080x1920).
    """
    project = db.query(VideoProject).filter(VideoProject.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Video project not found.")

    # Check if active job already running
    active_job = db.query(RenderJob).filter(
        RenderJob.project_id == project_id,
        RenderJob.status.in_(["queued", "processing"])
    ).first()
    if active_job:
        raise HTTPException(
            status_code=409,
            detail=f"Render job #{active_job.id} is already in progress ({active_job.status}, {active_job.progress_percent}%)."
        )

    job = video_renderer.start_render_job(
        project_id=project_id,
        is_preview=req.is_preview,
        hardware_mode=req.hardware_mode or "cpu_libx264"
    )
    return job


@router.get("/render-jobs", response_model=List[RenderJobResponse])
def list_render_jobs(project_id: Optional[int] = None, db: Session = Depends(get_db)):
    """Lists rendering jobs ordered by recency."""
    q = db.query(RenderJob)
    if project_id:
        q = q.filter(RenderJob.project_id == project_id)
    return q.order_by(RenderJob.id.desc()).all()


@router.get("/render-jobs/{job_id}", response_model=RenderJobResponse)
def get_render_job(job_id: int, db: Session = Depends(get_db)):
    """Retrieves live status and progress of a render job."""
    job = db.query(RenderJob).filter(RenderJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Render job not found.")
    return job


@router.post("/render-jobs/{job_id}/retry", response_model=RenderJobResponse)
def retry_render_job(job_id: int, db: Session = Depends(get_db)):
    """Retries a failed or cancelled render job."""
    old_job = db.query(RenderJob).filter(RenderJob.id == job_id).first()
    if not old_job:
        raise HTTPException(status_code=404, detail="Render job not found.")
    if old_job.status in ("queued", "processing"):
        raise HTTPException(status_code=400, detail="Job is currently active and cannot be retried.")

    new_job = video_renderer.start_render_job(
        project_id=old_job.project_id,
        is_preview=bool(old_job.is_preview),
        hardware_mode=old_job.hardware_mode
    )
    new_job.retry_count = old_job.retry_count + 1
    db.commit()
    db.refresh(new_job)
    return new_job


@router.post("/render-jobs/{job_id}/cancel")
def cancel_render_job(job_id: int, db: Session = Depends(get_db)):
    """Cancels a currently processing render job."""
    job = db.query(RenderJob).filter(RenderJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Render job not found.")

    if job.status not in ("queued", "processing"):
        raise HTTPException(status_code=400, detail=f"Job cannot be cancelled (current status: {job.status}).")

    cancelled = video_renderer.cancel_render_job(job_id)
    return {"message": "Cancellation requested.", "cancelled": cancelled}


# ---------------------------------------------------------
# Video Outputs & Streaming Endpoints
# ---------------------------------------------------------

@router.get("/outputs", response_model=List[VideoOutputResponse])
def list_video_outputs(project_id: Optional[int] = None, db: Session = Depends(get_db)):
    """Lists exported video output records."""
    q = db.query(VideoOutput)
    if project_id:
        q = q.filter(VideoOutput.project_id == project_id)
    return q.order_by(VideoOutput.id.desc()).all()


@router.get("/outputs/{output_id}", response_model=VideoOutputResponse)
def get_video_output(output_id: int, db: Session = Depends(get_db)):
    """Retrieves video export metadata and technical specifications."""
    out = db.query(VideoOutput).filter(VideoOutput.id == output_id).first()
    if not out:
        raise HTTPException(status_code=404, detail="Video output not found.")
    return out


@router.patch("/outputs/{output_id}/approval", response_model=VideoOutputResponse)
def update_video_approval(output_id: int, req: VideoApprovalUpdate, db: Session = Depends(get_db)):
    """Updates human review approval status of a rendered video export."""
    out = db.query(VideoOutput).filter(VideoOutput.id == output_id).first()
    if not out:
        raise HTTPException(status_code=404, detail="Video output not found.")

    out.approval_status = req.approval_status
    if req.approval_notes is not None:
        out.approval_notes = req.approval_notes

    # Sync back to project
    proj = db.query(VideoProject).filter(VideoProject.id == out.project_id).first()
    if proj:
        proj.approval_status = req.approval_status
        proj.approval_notes = req.approval_notes

    db.commit()
    db.refresh(out)
    return out


@router.get("/outputs/{output_id}/stream")
def stream_video_file(output_id: int, db: Session = Depends(get_db)):
    """Directly streams the MP4 video output for browser playback."""
    out = db.query(VideoOutput).filter(VideoOutput.id == output_id).first()
    if not out or not os.path.exists(out.file_path):
        raise HTTPException(status_code=404, detail="Video file not found on disk.")

    return FileResponse(
        path=out.file_path,
        media_type="video/mp4",
        filename=os.path.basename(out.file_path)
    )

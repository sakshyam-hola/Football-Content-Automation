"""
FootyFlow AI - Voice Management Router (Phase 5)
REST API endpoints for AI voice narration, personal voice upload & recording,
audio quality validation, segment synchronization, and audio asset lifecycle.
"""
import os
from typing import List, Optional, Dict
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.audio import AudioAsset, AudioSegment
from backend.services.tts_service import tts_service
from backend.services.recording_service import recording_service
from backend.schemas.voice import (
    AIVoiceGenerateRequest,
    VoiceRecordRequest,
    AudioAssetResponse,
    AudioSegmentResponse,
    AudioStatusUpdateRequest,
    AudioRegenerateRequest,
    VoiceProfileResponse,
    PronunciationDictionaryUpdate,
)

router = APIRouter(prefix="/api/v1/voice", tags=["Voice Generation Agent"])


# ---------------------------------------------------------------------------
# 1. AI Voice Generation
# ---------------------------------------------------------------------------
@router.post("/generate-ai", response_model=AudioAssetResponse)
async def generate_ai_narration(
    payload: AIVoiceGenerateRequest,
    db: Session = Depends(get_db)
):
    """
    Generates high-quality speech narration for an approved script using Edge-TTS Neural voices
    with offline Windows SAPI5 (pyttsx3) fallback and segment synchronization.
    """
    try:
        asset = await tts_service.generate_narration(
            db=db,
            script_id=payload.script_id,
            voice_id=payload.voice_id or "en-US-ChristopherNeural",
            speaking_speed=payload.speaking_speed or 1.0,
            voice_engine=payload.voice_engine or "edge-tts",
            segment_mode=payload.segment_mode if payload.segment_mode is not None else True
        )
        return asset
    except ValueError as val_err:
        raise HTTPException(status_code=400, detail=str(val_err))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"AI voice narration failed: {exc}")


# ---------------------------------------------------------------------------
# 2. Personal Voice: Upload Audio File
# ---------------------------------------------------------------------------
@router.post("/upload", response_model=AudioAssetResponse)
async def upload_voice_narration(
    script_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Uploads a personal voice recording (WAV, MP3, M4A, OGG) for a Phase 4 script.
    Normalizes loudness, checks duration against script targets, and calculates segment timings.
    """
    try:
        content_bytes = await file.read()
        asset = recording_service.save_uploaded_audio(
            db=db,
            script_id=script_id,
            file_bytes=content_bytes,
            original_filename=file.filename or "recording.wav"
        )
        return asset
    except ValueError as val_err:
        raise HTTPException(status_code=400, detail=str(val_err))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Voice upload failed: {exc}")


# ---------------------------------------------------------------------------
# 3. Personal Voice: In-Browser Recording
# ---------------------------------------------------------------------------
@router.post("/record", response_model=AudioAssetResponse)
async def save_browser_recording(
    payload: VoiceRecordRequest,
    db: Session = Depends(get_db)
):
    """
    Saves in-browser microphone recording for a script.
    Decodes audio base64, normalizes audio, and creates AudioAsset.
    """
    try:
        asset = recording_service.save_recorded_audio(
            db=db,
            script_id=payload.script_id,
            audio_base64=payload.audio_base64,
            format_ext=payload.format or "wav"
        )
        return asset
    except ValueError as val_err:
        raise HTTPException(status_code=400, detail=str(val_err))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Saving voice recording failed: {exc}")


# ---------------------------------------------------------------------------
# 4. Audio Asset Management & Queries
# ---------------------------------------------------------------------------
@router.get("/assets", response_model=List[AudioAssetResponse])
def list_audio_assets(
    script_id: Optional[int] = Query(None, description="Filter by script ID"),
    narration_method: Optional[str] = Query(None, description="'ai_generated', 'own_voice_recording', or 'own_voice_upload'"),
    approval_status: Optional[str] = Query(None, description="'pending', 'approved', or 'rejected'"),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db)
):
    """
    Lists narration audio assets with flexible filtering.
    """
    query = db.query(AudioAsset)
    if script_id:
        query = query.filter(AudioAsset.script_id == script_id)
    if narration_method and narration_method.lower() != "all":
        query = query.filter(AudioAsset.narration_method == narration_method.lower())
    if approval_status and approval_status.lower() != "all":
        query = query.filter(AudioAsset.approval_status == approval_status.lower())

    return query.order_by(AudioAsset.created_at.desc()).limit(limit).all()


@router.get("/assets/{asset_id}", response_model=AudioAssetResponse)
def get_audio_asset_detail(asset_id: int, db: Session = Depends(get_db)):
    """
    Retrieves complete metadata for an audio asset including synchronized segments and validation checks.
    """
    asset = db.query(AudioAsset).filter(AudioAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail=f"Audio asset #{asset_id} not found.")
    return asset


@router.patch("/assets/{asset_id}/status", response_model=AudioAssetResponse)
def update_audio_approval_status(
    asset_id: int,
    payload: AudioStatusUpdateRequest,
    db: Session = Depends(get_db)
):
    """
    Approves or rejects an audio asset for video production pipeline progression.
    """
    if payload.approval_status.lower() not in ["approved", "rejected", "pending"]:
        raise HTTPException(status_code=400, detail="Approval status must be 'approved', 'rejected', or 'pending'.")

    asset = db.query(AudioAsset).filter(AudioAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail=f"Audio asset #{asset_id} not found.")

    asset.approval_status = payload.approval_status.lower()
    if payload.approval_notes:
        asset.approval_notes = payload.approval_notes

    db.commit()
    db.refresh(asset)
    return asset


@router.delete("/assets/{asset_id}")
def delete_audio_asset(asset_id: int, db: Session = Depends(get_db)):
    """
    Deletes an unapproved audio asset and cleans up physical files from disk.
    Protected from deleting approved assets.
    """
    try:
        success = recording_service.delete_unapproved_asset(db, asset_id)
        if not success:
            raise HTTPException(status_code=404, detail=f"Audio asset #{asset_id} not found.")
        return {"success": True, "message": f"Audio asset #{asset_id} and associated files deleted."}
    except ValueError as val_err:
        raise HTTPException(status_code=400, detail=str(val_err))


@router.post("/assets/{asset_id}/regenerate", response_model=AudioAssetResponse)
async def regenerate_ai_narration(
    asset_id: int,
    payload: AudioRegenerateRequest = AudioRegenerateRequest(),
    db: Session = Depends(get_db)
):
    """
    Regenerates AI voice narration for an existing audio asset.
    """
    asset = db.query(AudioAsset).filter(AudioAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail=f"Audio asset #{asset_id} not found.")

    if asset.narration_method != "ai_generated":
        raise HTTPException(status_code=400, detail="Only AI-generated narration can be regenerated. Personal recordings should be re-recorded or re-uploaded.")

    voice_id = payload.voice_id or asset.voice_id
    speed = payload.speaking_speed or asset.speaking_speed
    engine = payload.voice_engine or asset.voice_engine

    try:
        new_asset = await tts_service.generate_narration(
            db=db,
            script_id=asset.script_id,
            voice_id=voice_id,
            speaking_speed=speed,
            voice_engine=engine,
            segment_mode=True
        )
        return new_asset
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Regeneration failed: {exc}")


@router.get("/assets/{asset_id}/segments", response_model=List[AudioSegmentResponse])
def get_audio_segments(asset_id: int, db: Session = Depends(get_db)):
    """
    Retrieves segment-level timing markers for audio-visual synchronization.
    """
    asset = db.query(AudioAsset).filter(AudioAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail=f"Audio asset #{asset_id} not found.")
    return asset.segments


# ---------------------------------------------------------------------------
# 5. Voices & Pronunciation Dictionary
# ---------------------------------------------------------------------------
@router.get("/voices", response_model=List[VoiceProfileResponse])
def list_available_voices():
    """
    Lists available AI voice personas for vertical football narration.
    """
    return tts_service.get_curated_voices()


@router.get("/pronunciations", response_model=Dict[str, str])
def get_pronunciation_dictionary():
    """
    Returns configured football name pronunciation correction mappings.
    """
    return tts_service.pronunciations


@router.put("/pronunciations", response_model=Dict[str, str])
def update_pronunciation_dictionary(payload: PronunciationDictionaryUpdate):
    """
    Updates or expands the custom football pronunciation dictionary.
    """
    tts_service.pronunciations.update(payload.pronunciations)
    return tts_service.pronunciations


# ---------------------------------------------------------------------------
# 6. Audio File Streaming
# ---------------------------------------------------------------------------
@router.get("/stream/{asset_id}")
def stream_audio_file(asset_id: int, db: Session = Depends(get_db)):
    """
    Streams audio file safely to the browser or player without path traversal risk.
    """
    asset = db.query(AudioAsset).filter(AudioAsset.id == asset_id).first()
    if not asset or not os.path.exists(asset.file_path):
        raise HTTPException(status_code=404, detail="Audio file not found on disk.")

    media_type = "audio/mpeg" if asset.format == "mp3" else "audio/wav"
    return FileResponse(path=asset.file_path, media_type=media_type, filename=os.path.basename(asset.file_path))

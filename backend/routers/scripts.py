"""
FootyFlow AI - Script Management Router (Phase 4)
REST API endpoints for vertical video script generation, review, status management,
regeneration, and source attribution verification.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.script import Script
from backend.services.script_generator import script_generator
from backend.schemas.script import (
    ScriptGenerateRequest,
    ScriptResponse,
    ScriptStatusUpdateRequest,
    ScriptRegenerateRequest,
    ScriptSourcesResponse,
)

router = APIRouter(prefix="/api/v1/scripts", tags=["AI Scriptwriter"])


@router.post("/generate", response_model=ScriptResponse)
async def generate_script(
    payload: ScriptGenerateRequest,
    db: Session = Depends(get_db)
):
    """
    Generates an original vertical football video script (30s, 45s, 60s)
    from an approved research topic.
    Rejects unapproved or pending topics with HTTP 400.
    """
    try:
        script = await script_generator.generate_script(
            db=db,
            topic_id=payload.topic_id,
            duration_target_sec=payload.duration_target_sec,
            tone=payload.tone or "Conversational & Engaging",
            force_heuristic=payload.force_heuristic or False
        )
        return script
    except ValueError as val_err:
        raise HTTPException(status_code=400, detail=str(val_err))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Script generation failed: {exc}")


@router.get("", response_model=List[ScriptResponse])
def list_scripts(
    topic_id: Optional[int] = Query(None, description="Filter by research topic ID"),
    approval_status: Optional[str] = Query(None, description="Filter by status: draft, approved, rejected"),
    duration_sec: Optional[int] = Query(None, description="Filter by target duration (30, 45, 60)"),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db)
):
    """
    Lists generated vertical football scripts with optional filtering.
    """
    return script_generator.get_scripts(
        db=db,
        topic_id=topic_id,
        approval_status=approval_status,
        duration_sec=duration_sec,
        limit=limit
    )


@router.get("/{script_id}", response_model=ScriptResponse)
def get_script_detail(script_id: int, db: Session = Depends(get_db)):
    """
    Retrieves full details of a generated script, including segments, visual directions,
    validation checks, and Policy Intelligence warnings.
    """
    script = db.query(Script).filter(Script.id == script_id).first()
    if not script:
        raise HTTPException(status_code=404, detail=f"Script with ID {script_id} not found.")
    return script


@router.patch("/{script_id}/status", response_model=ScriptResponse)
def update_script_status(
    script_id: int,
    payload: ScriptStatusUpdateRequest,
    db: Session = Depends(get_db)
):
    """
    Approves or rejects a script for production pipeline progression.
    """
    if payload.approval_status.lower() not in ["approved", "rejected", "draft"]:
        raise HTTPException(status_code=400, detail="Approval status must be 'approved', 'rejected', or 'draft'.")

    updated = script_generator.update_script_status(
        db=db,
        script_id=script_id,
        approval_status=payload.approval_status,
        notes=payload.approval_notes
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Script with ID {script_id} not found.")
    return updated


@router.post("/{script_id}/regenerate", response_model=ScriptResponse)
async def regenerate_script(
    script_id: int,
    payload: ScriptRegenerateRequest = ScriptRegenerateRequest(),
    db: Session = Depends(get_db)
):
    """
    Regenerates a script, archiving the current revision to ScriptVersion history.
    """
    try:
        updated = await script_generator.regenerate_script(
            db=db,
            script_id=script_id,
            duration_target_sec=payload.duration_target_sec,
            tone=payload.tone,
            instructions=payload.instructions,
            force_heuristic=payload.force_heuristic or False
        )
        return updated
    except ValueError as val_err:
        raise HTTPException(status_code=400, detail=str(val_err))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Script regeneration failed: {exc}")


@router.get("/{script_id}/sources", response_model=ScriptSourcesResponse)
def get_script_sources(script_id: int, db: Session = Depends(get_db)):
    """
    Retrieves verifiable source links and claim evidence for a generated script.
    """
    sources_data = script_generator.get_script_sources(db=db, script_id=script_id)
    if not sources_data:
        raise HTTPException(status_code=404, detail=f"Script with ID {script_id} not found.")
    return sources_data

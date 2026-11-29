"""
FootyFlow AI - Policy Intelligence Router
REST API endpoints for official policy monitoring, snapshot inspection,
change review, and structured creator rule management.
"""
from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.policy import PolicySource, PolicySnapshot, PolicyChange, PolicyRule
from backend.services.policy_service import policy_service
from backend.services.policy_scheduler import policy_scheduler
from backend.schemas.policy import (
    PolicySourceResponse,
    PolicySnapshotResponse,
    PolicyChangeResponse,
    PolicyChangeReviewRequest,
    PolicyRuleResponse,
    PolicyRuleVerifyRequest,
    PolicyCollectRequest,
    PolicyCollectResponse,
    PolicyStatusResponse,
)

router = APIRouter(prefix="/api/v1/policy", tags=["Policy Intelligence"])


@router.get("/status", response_model=PolicyStatusResponse)
def get_policy_status(db: Session = Depends(get_db)):
    """
    Returns high-level system status, last successful collection timestamp,
    outdated data warnings, and rule counts.
    """
    return policy_service.get_status_overview(db)


@router.get("/sources", response_model=List[PolicySourceResponse])
def list_policy_sources(
    platform: Optional[str] = Query(None, description="Filter by platform (youtube, instagram, tiktok)"),
    active_only: bool = Query(True, description="Only return active sources"),
    db: Session = Depends(get_db)
):
    """
    Returns registered authoritative official policy sources.
    """
    sources = policy_service.get_sources(db, platform=platform, active_only=active_only)
    return sources


@router.post("/collect", response_model=PolicyCollectResponse)
async def trigger_policy_collection(
    request: PolicyCollectRequest = PolicyCollectRequest()
):
    """
    Triggers an asynchronous policy crawl across official registered platform sources.
    Applies concurrency protection to prevent duplicate overlapping runs.
    """
    result = await policy_scheduler.trigger_collection(
        platform=request.platform,
        source_id=request.source_id,
        run_interpretation=request.run_interpretation
    )
    if result.get("status") == "already_running":
        raise HTTPException(
            status_code=409,
            detail="A policy collection run is already in progress. Please wait for it to complete."
        )
    return PolicyCollectResponse(**result)


@router.get("/snapshots", response_model=List[PolicySnapshotResponse])
def list_policy_snapshots(
    source_id: Optional[int] = Query(None, description="Filter by source ID"),
    platform: Optional[str] = Query(None, description="Filter by platform"),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db)
):
    """
    Lists historical snapshots of official policy pages.
    """
    query = db.query(PolicySnapshot)
    if source_id:
        query = query.filter(PolicySnapshot.source_id == source_id)
    if platform and platform.lower() != "all":
        query = query.filter(PolicySnapshot.platform == platform.lower())
    
    return query.order_by(PolicySnapshot.retrieved_at.desc()).limit(limit).all()


@router.get("/changes", response_model=List[PolicyChangeResponse])
def list_policy_changes(
    is_reviewed: Optional[int] = Query(None, description="Filter by review status (0: unreviewed, 1: reviewed)"),
    importance_level: Optional[str] = Query(None, description="Filter by importance (critical, high, medium, low)"),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db)
):
    """
    Lists detected policy changes between consecutive snapshots.
    """
    query = db.query(PolicyChange)
    if is_reviewed is not None:
        query = query.filter(PolicyChange.is_reviewed == is_reviewed)
    if importance_level:
        query = query.filter(PolicyChange.importance_level == importance_level.lower())

    return query.order_by(PolicyChange.created_at.desc()).limit(limit).all()


@router.patch("/changes/{change_id}/review", response_model=PolicyChangeResponse)
def review_policy_change(
    change_id: int,
    payload: PolicyChangeReviewRequest,
    db: Session = Depends(get_db)
):
    """
    Marks a policy change as reviewed and records auditor verification status.
    """
    change = db.query(PolicyChange).filter(PolicyChange.id == change_id).first()
    if not change:
        raise HTTPException(status_code=404, detail=f"Policy change with ID {change_id} not found.")

    change.is_reviewed = 1 if payload.is_reviewed else 0
    change.reviewed_by = payload.reviewed_by
    change.reviewed_at = datetime.now(timezone.utc)
    if payload.verification_status:
        change.verification_status = payload.verification_status
    if payload.notes:
        change.notes = payload.notes

    db.commit()
    db.refresh(change)
    return change


@router.get("/rules", response_model=List[PolicyRuleResponse])
def list_policy_rules(
    platform: Optional[str] = Query(None, description="Filter by platform"),
    category: Optional[str] = Query(None, description="Filter by category"),
    verification_status: Optional[str] = Query(None, description="Filter by human verification status"),
    search: Optional[str] = Query(None, description="Search keyword in rule description or guidance"),
    limit: int = Query(100, ge=1, le=300),
    db: Session = Depends(get_db)
):
    """
    Queries actionable creator rules extracted from official policy documentation.
    """
    query = db.query(PolicyRule).filter(PolicyRule.is_active == 1)

    if platform and platform.lower() != "all":
        query = query.filter(PolicyRule.platform == platform.lower())
    if category and category.lower() != "all":
        query = query.filter(PolicyRule.category == category.lower())
    if verification_status and verification_status.lower() != "all":
        query = query.filter(PolicyRule.human_verification_status == verification_status.lower())
    if search:
        search_fmt = f"%{search.strip()}%"
        query = query.filter(
            (PolicyRule.rule_description.ilike(search_fmt))
            | (PolicyRule.avoid_guidance.ilike(search_fmt))
            | (PolicyRule.do_guidance.ilike(search_fmt))
        )

    return query.order_by(PolicyRule.confidence_level.desc(), PolicyRule.created_at.desc()).limit(limit).all()


@router.patch("/rules/{rule_id}/verify", response_model=PolicyRuleResponse)
def verify_policy_rule(
    rule_id: int,
    payload: PolicyRuleVerifyRequest,
    db: Session = Depends(get_db)
):
    """
    Updates the human verification status of an individual policy rule.
    """
    rule = db.query(PolicyRule).filter(PolicyRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail=f"Policy rule with ID {rule_id} not found.")

    if payload.human_verification_status not in ["verified", "rejected", "unreviewed"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid status. Allowed values: 'verified', 'rejected', 'unreviewed'."
        )

    rule.human_verification_status = payload.human_verification_status
    rule.last_verified_date = datetime.now(timezone.utc)
    db.commit()
    db.refresh(rule)
    return rule

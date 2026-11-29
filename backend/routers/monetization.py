"""
FootyFlow AI - Monetization Guardian API Router (Phase 7 – Stage 4)
REST endpoints for automated monetization risk screening, multi-platform findings,
asynchronous worker queue telemetry, and human editorial review.
"""

import logging
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.video import VideoProject
from backend.models.monetization import (
    MonetizationAssessment,
    PlatformAssessment,
    MonetizationFinding,
    AssessmentReview,
    ExecutionStatus,
    ReviewStatus,
    FindingSeverity,
    OverallRiskStatus,
)
from backend.schemas.monetization import (
    AssessmentCreate,
    AssessmentSummary,
    AssessmentDetail,
    AssessmentStatusResponse,
    FindingDetail,
    GroupedFindingsResponse,
    ReviewSubmission,
    MonetizationSystemStatus,
)
from backend.agents.monetization_agent import monetization_guardian_agent
from backend.services.monetization_queue import (
    monetization_worker_queue,
    MonetizationQueueFullException,
)

logger = logging.getLogger("FootyFlow.MonetizationRouter")

router = APIRouter(prefix="/api/v1/monetization", tags=["Monetization Guardian"])


# --------------------------------------------------------------------------
# 1. Enqueue Assessment
# --------------------------------------------------------------------------

@router.post(
    "/assessments",
    response_model=AssessmentSummary,
    status_code=status.HTTP_201_CREATED,
    summary="Create and enqueue an assessment for a video project",
)
def create_assessment(
    payload: AssessmentCreate,
    db: Session = Depends(get_db),
):
    """
    Creates a new monetization assessment record in 'queued' state and submits
    it to the bounded async worker queue. Returns immediately without waiting
    for worker execution to complete.
    """
    # 1. Verify VideoProject exists
    project = db.get(VideoProject, payload.video_project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"VideoProject #{payload.video_project_id} not found.",
        )

    # 2. Enqueue assessment safely
    try:
        assessment = monetization_guardian_agent.enqueue_assessment(
            project_id=payload.video_project_id,
            db=db,
        )
        return assessment
    except MonetizationQueueFullException as queue_err:
        logger.warning(
            "Monetization queue full for VideoProject #%d: %s",
            payload.video_project_id,
            queue_err.message,
        )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=queue_err.message,
        )
    except RuntimeError as run_err:
        logger.error(
            "Monetization queue unavailable for VideoProject #%d: %s",
            payload.video_project_id,
            run_err,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Monetization assessment queue is currently unavailable: {run_err}",
        )
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(val_err),
        )
    except Exception as exc:
        logger.error(
            "Failed to enqueue assessment for VideoProject #%d: %s",
            payload.video_project_id,
            exc,
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to enqueue monetization assessment: {exc}",
        )


# --------------------------------------------------------------------------
# 2. List Assessment History
# --------------------------------------------------------------------------

@router.get(
    "/assessments",
    response_model=List[AssessmentSummary],
    summary="List assessment history with pagination and optional filters",
)
def list_assessments(
    video_project_id: Optional[int] = Query(None, description="Filter by VideoProject ID"),
    execution_status: Optional[str] = Query(None, description="Filter by execution status (queued, running, completed, failed, incomplete)"),
    overall_risk: Optional[str] = Query(None, description="Filter by overall risk category"),
    review_status: Optional[str] = Query(None, description="Filter by human review status (pending, approved, rejected, overridden)"),
    skip: int = Query(0, ge=0, description="Offset pagination"),
    limit: int = Query(50, ge=1, le=200, description="Maximum items per page"),
    db: Session = Depends(get_db),
):
    """
    Lists historical assessments with optional filtering and pagination.
    Assessments are strictly additive and ordered newest first.
    """
    query = db.query(MonetizationAssessment)

    if video_project_id is not None:
        query = query.filter(MonetizationAssessment.video_project_id == video_project_id)

    if execution_status:
        try:
            exec_enum = ExecutionStatus(execution_status.lower())
            query = query.filter(MonetizationAssessment.execution_status == exec_enum)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid execution_status '{execution_status}'. Valid choices: {[e.value for e in ExecutionStatus]}",
            )

    if overall_risk:
        try:
            risk_enum = OverallRiskStatus(overall_risk.lower())
            query = query.filter(MonetizationAssessment.overall_risk == risk_enum)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid overall_risk '{overall_risk}'. Valid choices: {[r.value for r in OverallRiskStatus]}",
            )

    if review_status:
        try:
            rev_enum = ReviewStatus(review_status.lower())
            query = query.filter(MonetizationAssessment.review_status == rev_enum)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid review_status '{review_status}'. Valid choices: {[s.value for s in ReviewStatus]}",
            )

    assessments = (
        query.order_by(MonetizationAssessment.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return assessments


# --------------------------------------------------------------------------
# 3. Retrieve Assessment Details
# --------------------------------------------------------------------------

@router.get(
    "/assessments/{assessment_id}",
    response_model=AssessmentDetail,
    summary="Retrieve assessment details including platform findings and review history",
)
def get_assessment(
    assessment_id: int,
    db: Session = Depends(get_db),
):
    """
    Retrieves full details for a monetization assessment, including individual
    platform assessments, deterministic findings, review history, and any interruption data.
    """
    assessment = db.get(MonetizationAssessment, assessment_id)
    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"MonetizationAssessment #{assessment_id} not found.",
        )
    return assessment


# --------------------------------------------------------------------------
# 4. Retrieve Execution and Review Status
# --------------------------------------------------------------------------

@router.get(
    "/assessments/{assessment_id}/status",
    response_model=AssessmentStatusResponse,
    summary="Retrieve execution and review status for an assessment",
)
def get_assessment_status(
    assessment_id: int,
    db: Session = Depends(get_db),
):
    """
    Retrieves a lightweight status payload with execution status, overall risk,
    risk score, and review status.
    """
    assessment = db.get(MonetizationAssessment, assessment_id)
    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"MonetizationAssessment #{assessment_id} not found.",
        )
    return assessment


# --------------------------------------------------------------------------
# 5. Retrieve Grouped Platform Findings
# --------------------------------------------------------------------------

@router.get(
    "/assessments/{assessment_id}/findings",
    response_model=GroupedFindingsResponse,
    summary="Retrieve findings grouped by platform with optional severity/status filters",
)
def get_assessment_findings(
    assessment_id: int,
    platform: Optional[str] = Query(None, description="Filter by platform (youtube, instagram, tiktok)"),
    severity: Optional[str] = Query(None, description="Filter by severity (info, low, medium, high, critical)"),
    resolved: Optional[bool] = Query(None, description="Filter by finding resolution status"),
    db: Session = Depends(get_db),
):
    """
    Retrieves findings for an assessment, grouped by platform.
    Supports filtering by specific platform, finding severity, and resolution status.
    """
    assessment = db.get(MonetizationAssessment, assessment_id)
    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"MonetizationAssessment #{assessment_id} not found.",
        )

    # Validate severity if provided
    sev_filter: Optional[FindingSeverity] = None
    if severity:
        try:
            sev_filter = FindingSeverity(severity.lower())
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid severity '{severity}'. Valid choices: {[s.value for s in FindingSeverity]}",
            )

    platform_filter = platform.lower().strip() if platform else None

    grouped: Dict[str, List[FindingDetail]] = {}
    total_count = 0

    for pa in assessment.platform_assessments:
        if platform_filter and pa.platform.lower() != platform_filter:
            continue

        plat_findings = []
        for f in pa.findings:
            if sev_filter and f.severity != sev_filter:
                continue
            if resolved is not None and f.resolved != resolved:
                continue

            plat_findings.append(FindingDetail.model_validate(f))
            total_count += 1

        grouped[pa.platform] = plat_findings

    return GroupedFindingsResponse(
        assessment_id=assessment.id,
        total_findings=total_count,
        platforms=grouped,
    )


# --------------------------------------------------------------------------
# 6. Submit Human Editorial Review Decision
# --------------------------------------------------------------------------

@router.patch(
    "/assessments/{assessment_id}/review",
    response_model=AssessmentDetail,
    summary="Submit a human review decision and reviewer notes",
)
def submit_assessment_review(
    assessment_id: int,
    payload: ReviewSubmission,
    db: Session = Depends(get_db),
):
    """
    Submits a human editorial review decision ('approved', 'rejected', or 'overridden')
    with reviewer name and optional notes.

    CRITICAL RULES:
    1. Human review status is strictly separate from automated execution status.
    2. Assessments must reach 'completed' execution status before review decisions can be submitted.
    3. Review decisions cannot set review_status back to 'pending'.
    4. Duplicate identical transitions are rejected.
    5. Review actions can NEVER modify automated findings, risk scores, or overall risk status.
    6. All review decisions are appended to the historical audit trail.
    """
    assessment = db.get(MonetizationAssessment, assessment_id)
    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"MonetizationAssessment #{assessment_id} not found.",
        )

    # Validate execution status: only completed assessments can be reviewed
    if assessment.execution_status != ExecutionStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Cannot review assessment #{assessment_id} in '{assessment.execution_status.value}' state. "
                "Assessments must be 'completed' before human review decisions can be recorded."
            ),
        )

    # Validate reviewer name
    reviewer_name = payload.reviewer.strip() if payload.reviewer else ""
    if not reviewer_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Reviewer name cannot be empty.",
        )

    # Convert status to ReviewStatus enum safely
    try:
        status_enum = ReviewStatus(payload.status)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid review decision '{payload.status}'. Valid choices: 'approved', 'rejected', 'overridden'.",
        )

    # Validate decision state: cannot submit pending
    if status_enum == ReviewStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid review decision 'pending'. Review decision must be 'approved', 'rejected', or 'overridden'.",
        )

    # Prevent duplicate identical review transitions
    current_rev_status = (
        assessment.review_status
        if isinstance(assessment.review_status, ReviewStatus)
        else ReviewStatus(assessment.review_status)
    )
    if current_rev_status == status_enum:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Assessment #{assessment_id} is already in '{status_enum.value}' review status.",
        )

    # Record historical review entry
    review_record = AssessmentReview(
        assessment_id=assessment.id,
        reviewer=reviewer_name,
        status=status_enum,
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(review_record)

    # Update human review status ONLY — automated findings, risk_score, and overall_risk are NOT modified
    assessment.review_status = status_enum
    db.commit()
    db.refresh(assessment)

    logger.info(
        "Human review recorded for assessment #%d: status '%s' by reviewer '%s'.",
        assessment.id,
        status_enum.value,
        reviewer_name,
    )

    return assessment


# --------------------------------------------------------------------------
# 7. Queue Telemetry
# --------------------------------------------------------------------------

@router.get(
    "/queue/status",
    response_model=MonetizationSystemStatus,
    summary="Retrieve worker queue runtime telemetry and capacity",
)
def get_queue_status():
    """Returns thread-safe runtime telemetry for the monetization async worker queue."""
    status_data = monetization_worker_queue.get_status()
    last_run_str = status_data.get("last_run")
    last_run_dt = datetime.fromisoformat(last_run_str) if last_run_str else None

    return MonetizationSystemStatus(
        active_jobs=status_data.get("active_jobs", 0),
        queue_length=status_data.get("queue_length", 0),
        worker_capacity=status_data.get("worker_capacity", 2),
        last_run=last_run_dt,
    )

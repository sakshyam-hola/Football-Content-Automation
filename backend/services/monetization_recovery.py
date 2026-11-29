"""
FootyFlow AI - Monetization Restart Recovery (Phase 7 – Stage 3)
Recovers uncompleted or interrupted monetization assessments left in 'queued' or 'running'
states following a backend restart or unexpected process termination.

Idempotently creates an AssessmentInterruptionFinding without violating unique constraints,
marks unrecoverable assessments as 'failed', and preserves historical audit trails.
"""

import logging
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from backend.models.monetization import (
    MonetizationAssessment,
    AssessmentInterruptionFinding,
    ExecutionStatus,
)

logger = logging.getLogger("FootyFlow.MonetizationRecovery")


def recover_interrupted_assessments(db: Session) -> Dict[str, Any]:
    """
    Scans database for assessments left in 'queued' or 'running' states during startup.
    Marks them as 'failed' and records an AssessmentInterruptionFinding.
    Guaranteed idempotent: will not create duplicate interruption records on repeated restarts.
    """
    interrupted_assessments = (
        db.query(MonetizationAssessment)
        .filter(MonetizationAssessment.execution_status.in_([
            ExecutionStatus.QUEUED,
            ExecutionStatus.RUNNING,
        ]))
        .all()
    )

    recovered_count = 0
    recovered_ids: List[int] = []

    for assessment in interrupted_assessments:
        prev_status = assessment.execution_status.value
        assessment.execution_status = ExecutionStatus.FAILED

        # Update any pending or running child platform assessments
        for pa in assessment.platform_assessments:
            if pa.execution_status in [ExecutionStatus.QUEUED, ExecutionStatus.RUNNING]:
                pa.execution_status = ExecutionStatus.FAILED

        # Idempotently check if an interruption finding already exists
        existing_interruption = (
            db.query(AssessmentInterruptionFinding)
            .filter(AssessmentInterruptionFinding.assessment_id == assessment.id)
            .first()
        )

        if not existing_interruption:
            interruption = AssessmentInterruptionFinding(
                assessment_id=assessment.id,
                reason="backend_restart",
                details=(
                    f"Assessment was interrupted in '{prev_status}' state due to a "
                    "backend restart, process termination, or unhandled worker crash."
                )
            )
            db.add(interruption)

        recovered_count += 1
        recovered_ids.append(assessment.id)

    if recovered_count > 0:
        db.commit()
        logger.warning(
            "Recovered %d interrupted monetization assessment(s) (IDs: %s). Marked as failed.",
            recovered_count,
            recovered_ids,
        )
    else:
        logger.info("Monetization restart recovery check: no interrupted assessments found.")

    return {
        "recovered_count": recovered_count,
        "recovered_ids": recovered_ids,
    }

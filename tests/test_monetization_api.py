"""
FootyFlow AI - Monetization Guardian API Integration Tests (Phase 7 – Stage 4).
Tests:
1. POST /api/v1/monetization/assessments (enqueue assessment, immediate response)
2. 404 on missing or invalid VideoProject
3. 429 on worker queue full
4. 503 on worker queue shutdown / unavailable
5. GET /api/v1/monetization/assessments (listing, pagination, ordering, filters)
6. GET /api/v1/monetization/assessments/{id} (full detail, platform breakdown, reviews)
7. GET /api/v1/monetization/assessments/{id}/status (lightweight status telemetry)
8. GET /api/v1/monetization/assessments/{id}/findings (grouped findings, platform/severity filters)
9. 404 on non-existent assessments
10. PATCH /api/v1/monetization/assessments/{id}/review (valid decisions: approved, rejected, overridden)
11. Rejection of review on running/queued assessments (must be completed first)
12. Validation of reviewer name (non-empty)
13. Prevention of duplicate review transitions
14. Rejection of 'pending' as a review decision
15. Integrity preservation: human review cannot modify automated findings or risk scores
16. GET /api/v1/monetization/queue/status (queue telemetry)
"""

import uuid
import pytest
from datetime import datetime, timezone
from unittest.mock import patch
from fastapi.testclient import TestClient

from backend.main import app
from backend.database import SessionLocal, init_db
from backend.models.script import Script
from backend.models.audio import AudioAsset
from backend.models.video import VideoProject
from backend.models.policy import PolicySource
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
from backend.services.monetization_queue import (
    MonetizationQueueFullException,
    MonetizationWorkerQueue,
)
from backend.agents.monetization_agent import monetization_guardian_agent

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    init_db()


@pytest.fixture
def db_session():
    session = SessionLocal()
    yield session
    session.rollback()
    session.close()


@pytest.fixture
def sample_video_project(db_session):
    """Creates a minimal valid VideoProject in database."""
    script = Script(
        topic_id=1,
        title=f"Tactical Video {uuid.uuid4().hex[:6]}",
        hook="Tactical hook",
        introduction="Intro",
        main_story="Main tactical story",
        conclusion="Conclusion",
        full_narration="Full narration script text",
    )
    db_session.add(script)
    db_session.flush()

    audio = AudioAsset(
        script_id=script.id,
        file_path="audio/test.wav",
        mime_type="audio/wav",
        duration_sec=30.0,
    )
    db_session.add(audio)
    db_session.flush()

    project = VideoProject(
        title="Test Tactical Video Project",
        script_id=script.id,
        audio_asset_id=audio.id,
        status="completed",
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)

    return project


@pytest.fixture
def sample_completed_assessment(db_session, sample_video_project):
    """Creates a completed assessment with platform assessments and findings."""
    assessment = MonetizationAssessment(
        video_project_id=sample_video_project.id,
        execution_status=ExecutionStatus.COMPLETED,
        overall_risk=OverallRiskStatus.LOW_RISK,
        risk_score=15,
        review_status=ReviewStatus.PENDING,
    )
    db_session.add(assessment)
    db_session.flush()

    # Create YouTube platform assessment with 2 findings
    pa_yt = PlatformAssessment(
        assessment_id=assessment.id,
        platform="youtube",
        execution_status=ExecutionStatus.COMPLETED,
    )
    pa_ig = PlatformAssessment(
        assessment_id=assessment.id,
        platform="instagram",
        execution_status=ExecutionStatus.COMPLETED,
    )
    db_session.add_all([pa_yt, pa_ig])
    db_session.flush()

    f1 = MonetizationFinding(
        platform_assessment_id=pa_yt.id,
        severity=FindingSeverity.LOW,
        description="Original commentary with clear analytical perspective",
        location="scene 1",
        resolved=False,
    )
    f2 = MonetizationFinding(
        platform_assessment_id=pa_yt.id,
        severity=FindingSeverity.HIGH,
        description="Possible broadcast match footage snippet detected",
        location="scene 2",
        resolved=False,
    )
    f3 = MonetizationFinding(
        platform_assessment_id=pa_ig.id,
        severity=FindingSeverity.INFO,
        description="Aspect ratio 9:16 confirmed for Reels",
        location="meta",
        resolved=True,
    )
    db_session.add_all([f1, f2, f3])
    db_session.commit()
    db_session.refresh(assessment)

    return assessment


# ==========================================================================
# 1. POST /api/v1/monetization/assessments Tests
# ==========================================================================

def test_create_assessment_success(sample_video_project):
    """POST /assessments enqueues assessment and returns HTTP 201 immediately."""
    payload = {"video_project_id": sample_video_project.id}
    response = client.post("/api/v1/monetization/assessments", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert data["video_project_id"] == sample_video_project.id
    assert data["execution_status"] in ["queued", "running", "completed"]
    assert data["review_status"] == "pending"
    assert "id" in data


def test_create_assessment_missing_project():
    """POST /assessments with non-existent project returns HTTP 404."""
    payload = {"video_project_id": 9999999}
    response = client.post("/api/v1/monetization/assessments", json=payload)

    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_create_assessment_queue_full(sample_video_project):
    """POST /assessments returns HTTP 429 when queue capacity is exceeded."""
    with patch.object(
        monetization_guardian_agent,
        "enqueue_assessment",
        side_effect=MonetizationQueueFullException(max_queue_size=10, current_queue_length=10),
    ):
        payload = {"video_project_id": sample_video_project.id}
        response = client.post("/api/v1/monetization/assessments", json=payload)

        assert response.status_code == 429
        assert "capacity reached" in response.json()["detail"].lower()


def test_create_assessment_queue_shutdown(sample_video_project):
    """POST /assessments returns HTTP 503 when worker queue has been shut down."""
    with patch.object(
        monetization_guardian_agent,
        "enqueue_assessment",
        side_effect=RuntimeError("MonetizationWorkerQueue has been shut down."),
    ):
        payload = {"video_project_id": sample_video_project.id}
        response = client.post("/api/v1/monetization/assessments", json=payload)

        assert response.status_code == 503
        assert "unavailable" in response.json()["detail"].lower()


# ==========================================================================
# 2. GET /api/v1/monetization/assessments Listing & Filters
# ==========================================================================

def test_list_assessments_basic(sample_completed_assessment):
    """GET /assessments returns list with pagination."""
    response = client.get("/api/v1/monetization/assessments?limit=10")

    assert response.status_code == 200
    items = response.json()
    assert isinstance(items, list)
    assert len(items) >= 1
    # Check newest first
    ids = [item["id"] for item in items]
    assert sample_completed_assessment.id in ids


def test_list_assessments_filter_by_project(sample_completed_assessment, sample_video_project):
    """GET /assessments?video_project_id=X filters correctly."""
    url = f"/api/v1/monetization/assessments?video_project_id={sample_video_project.id}"
    response = client.get(url)

    assert response.status_code == 200
    items = response.json()
    assert len(items) >= 1
    for item in items:
        assert item["video_project_id"] == sample_video_project.id


def test_list_assessments_filter_by_statuses(sample_completed_assessment):
    """GET /assessments with execution_status, overall_risk, review_status filters."""
    url = "/api/v1/monetization/assessments?execution_status=completed&overall_risk=low_risk&review_status=pending"
    response = client.get(url)

    assert response.status_code == 200
    items = response.json()
    assert len(items) >= 1
    for item in items:
        assert item["execution_status"] == "completed"
        assert item["overall_risk"] == "low_risk"
        assert item["review_status"] == "pending"


def test_list_assessments_invalid_filter_choice():
    """GET /assessments with invalid filter value returns HTTP 400."""
    response = client.get("/api/v1/monetization/assessments?execution_status=bogus_status")
    assert response.status_code == 400
    assert "Invalid execution_status" in response.json()["detail"]


# ==========================================================================
# 3. GET /api/v1/monetization/assessments/{id} Detail Tests
# ==========================================================================

def test_get_assessment_detail_success(sample_completed_assessment):
    """GET /assessments/{id} returns full assessment detail."""
    url = f"/api/v1/monetization/assessments/{sample_completed_assessment.id}"
    response = client.get(url)

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == sample_completed_assessment.id
    assert data["execution_status"] == "completed"
    assert data["overall_risk"] == "low_risk"
    assert "platform_assessments" in data
    assert len(data["platform_assessments"]) >= 2

    # Check platforms
    plat_names = {pa["platform"] for pa in data["platform_assessments"]}
    assert "youtube" in plat_names
    assert "instagram" in plat_names


def test_get_assessment_detail_not_found():
    """GET /assessments/{id} for non-existent assessment returns HTTP 404."""
    response = client.get("/api/v1/monetization/assessments/9999999")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


# ==========================================================================
# 4. GET /api/v1/monetization/assessments/{id}/status Tests
# ==========================================================================

def test_get_assessment_status_success(sample_completed_assessment):
    """GET /assessments/{id}/status returns lightweight status."""
    url = f"/api/v1/monetization/assessments/{sample_completed_assessment.id}/status"
    response = client.get(url)

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == sample_completed_assessment.id
    assert data["execution_status"] == "completed"
    assert data["overall_risk"] == "low_risk"
    assert data["risk_score"] == 15
    assert data["review_status"] == "pending"


def test_get_assessment_status_not_found():
    """GET /assessments/{id}/status returns 404 for missing assessment."""
    response = client.get("/api/v1/monetization/assessments/9999999/status")
    assert response.status_code == 404


# ==========================================================================
# 5. GET /api/v1/monetization/assessments/{id}/findings Grouped Tests
# ==========================================================================

def test_get_assessment_findings_grouped(sample_completed_assessment):
    """GET /assessments/{id}/findings returns findings grouped by platform."""
    url = f"/api/v1/monetization/assessments/{sample_completed_assessment.id}/findings"
    response = client.get(url)

    assert response.status_code == 200
    data = response.json()
    assert data["assessment_id"] == sample_completed_assessment.id
    assert data["total_findings"] == 3
    assert "youtube" in data["platforms"]
    assert "instagram" in data["platforms"]
    assert len(data["platforms"]["youtube"]) == 2
    assert len(data["platforms"]["instagram"]) == 1


def test_get_assessment_findings_filter_platform(sample_completed_assessment):
    """GET /assessments/{id}/findings?platform=youtube filters by platform."""
    url = f"/api/v1/monetization/assessments/{sample_completed_assessment.id}/findings?platform=youtube"
    response = client.get(url)

    assert response.status_code == 200
    data = response.json()
    assert data["total_findings"] == 2
    assert "youtube" in data["platforms"]
    assert "instagram" not in data["platforms"]


def test_get_assessment_findings_filter_severity(sample_completed_assessment):
    """GET /assessments/{id}/findings?severity=high filters by severity."""
    url = f"/api/v1/monetization/assessments/{sample_completed_assessment.id}/findings?severity=high"
    response = client.get(url)

    assert response.status_code == 200
    data = response.json()
    assert data["total_findings"] == 1
    assert data["platforms"]["youtube"][0]["severity"] == "high"


def test_get_assessment_findings_invalid_severity(sample_completed_assessment):
    """GET /assessments/{id}/findings with invalid severity returns HTTP 400."""
    url = f"/api/v1/monetization/assessments/{sample_completed_assessment.id}/findings?severity=unknown_sev"
    response = client.get(url)

    assert response.status_code == 400
    assert "Invalid severity" in response.json()["detail"]


def test_get_assessment_findings_not_found():
    """GET /assessments/{id}/findings returns 404 for missing assessment."""
    response = client.get("/api/v1/monetization/assessments/9999999/findings")
    assert response.status_code == 404


# ==========================================================================
# 6. PATCH /api/v1/monetization/assessments/{id}/review Human Review Tests
# ==========================================================================

def test_submit_review_approved_success(sample_completed_assessment):
    """PATCH /assessments/{id}/review approves assessment and adds review record."""
    url = f"/api/v1/monetization/assessments/{sample_completed_assessment.id}/review"
    payload = {
        "reviewer": "Senior Editor Tim",
        "status": "approved",
        "notes": "Original script and verified graphic diagrams confirmed compliant.",
    }
    response = client.patch(url, json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["review_status"] == "approved"
    assert data["execution_status"] == "completed"
    # Automated risk and score are unchanged
    assert data["overall_risk"] == "low_risk"
    assert data["risk_score"] == 15

    # Check reviews audit history
    assert len(data["reviews"]) == 1
    assert data["reviews"][0]["reviewer"] == "Senior Editor Tim"
    assert data["reviews"][0]["status"] == "approved"
    assert "Original script" in data["reviews"][0]["notes"]


def test_submit_review_rejection_and_override(sample_completed_assessment):
    """Submits rejection, then override, proving multiple review audit trail entries."""
    url = f"/api/v1/monetization/assessments/{sample_completed_assessment.id}/review"

    # 1. Reject
    r1 = client.patch(url, json={"reviewer": "Reviewer A", "status": "rejected", "notes": "Risk too high"})
    assert r1.status_code == 200
    assert r1.json()["review_status"] == "rejected"

    # 2. Override
    r2 = client.patch(url, json={"reviewer": "Lead Editor B", "status": "overridden", "notes": "Fair use license verified manually"})
    assert r2.status_code == 200
    data = r2.json()
    assert data["review_status"] == "overridden"
    assert len(data["reviews"]) == 2
    assert data["reviews"][0]["status"] == "rejected"
    assert data["reviews"][1]["status"] == "overridden"


def test_submit_review_rejects_duplicate_transition(sample_completed_assessment):
    """Submitting identical review status twice is rejected with HTTP 400."""
    url = f"/api/v1/monetization/assessments/{sample_completed_assessment.id}/review"
    # First approval
    r1 = client.patch(url, json={"reviewer": "Editor 1", "status": "approved", "notes": "Approved"})
    assert r1.status_code == 200

    # Second approval of already approved assessment must fail
    r2 = client.patch(url, json={"reviewer": "Editor 2", "status": "approved", "notes": "Approved again"})
    assert r2.status_code == 400
    assert "already in 'approved' review status" in r2.json()["detail"]


def test_submit_review_rejects_pending_status(sample_completed_assessment):
    """Submitting 'pending' as a review decision is rejected with HTTP 400."""
    url = f"/api/v1/monetization/assessments/{sample_completed_assessment.id}/review"
    response = client.patch(url, json={"reviewer": "Editor", "status": "pending"})

    assert response.status_code == 400
    assert "Invalid review decision 'pending'" in response.json()["detail"]


def test_submit_review_rejects_empty_reviewer(sample_completed_assessment):
    """Submitting review with empty reviewer name is rejected with HTTP 400."""
    url = f"/api/v1/monetization/assessments/{sample_completed_assessment.id}/review"
    response = client.patch(url, json={"reviewer": "   ", "status": "approved"})

    assert response.status_code == 400
    assert "Reviewer name cannot be empty" in response.json()["detail"]


def test_submit_review_on_running_assessment(db_session, sample_video_project):
    """Cannot review an assessment that has not reached 'completed' execution status."""
    assessment = MonetizationAssessment(
        video_project_id=sample_video_project.id,
        execution_status=ExecutionStatus.RUNNING,
        overall_risk=OverallRiskStatus.INCOMPLETE,
        review_status=ReviewStatus.PENDING,
    )
    db_session.add(assessment)
    db_session.commit()

    url = f"/api/v1/monetization/assessments/{assessment.id}/review"
    response = client.patch(url, json={"reviewer": "Editor", "status": "approved"})

    assert response.status_code == 400
    assert "running" in response.json()["detail"]
    assert "must be 'completed'" in response.json()["detail"]


def test_submit_review_not_found():
    """PATCH /assessments/{id}/review returns 404 for missing assessment."""
    response = client.patch("/api/v1/monetization/assessments/9999999/review", json={"reviewer": "Editor", "status": "approved"})
    assert response.status_code == 404


# ==========================================================================
# 7. GET /api/v1/monetization/queue/status Telemetry Tests
# ==========================================================================

def test_get_queue_status_telemetry():
    """GET /queue/status returns thread-safe queue status."""
    response = client.get("/api/v1/monetization/queue/status")

    assert response.status_code == 200
    data = response.json()
    assert "active_jobs" in data
    assert "queue_length" in data
    assert "worker_capacity" in data
    assert data["worker_capacity"] >= 1

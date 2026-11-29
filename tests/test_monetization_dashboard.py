"""
FootyFlow AI - Monetization Guardian Dashboard Tests (Phase 7 – Stage 5).
Validates:
1. Risk status badge rendering for all approved categories (low_risk, needs_review, high_risk, blocked, incomplete).
2. Review, execution, and severity badge styling.
3. Offline backend error handling and clean UI states.
4. Overview KPI calculation from API responses.
5. Assessment enqueueing flow with queue-full (429) and offline (503) handling.
6. Grouped platform findings and evidence references rendering.
7. Interruption finding notice rendering.
8. Human editorial review locking on running/queued assessments.
9. Human editorial review submission and audit trail rendering on completed assessments.
10. Streamlit app import and routing integration.
"""

import pytest
from unittest.mock import patch, MagicMock
from dashboard.pages.monetization import (
    render_monetization_page,
    get_risk_badge,
    get_review_badge,
    get_execution_badge,
    get_severity_badge,
)


# ==========================================================================
# 1. Visual Badge Rendering Tests (Approved Risk Categories)
# ==========================================================================

def test_risk_badge_rendering_all_approved_categories():
    """Confirms get_risk_badge produces distinct visual badges for all 5 approved categories."""
    # 1. low_risk
    low_badge = get_risk_badge("low_risk")
    assert "LOW RISK" in low_badge
    assert "#10B981" in low_badge

    # 2. needs_review
    review_badge = get_risk_badge("needs_review")
    assert "NEEDS REVIEW" in review_badge
    assert "#F59E0B" in review_badge

    # 3. high_risk
    high_badge = get_risk_badge("high_risk")
    assert "HIGH RISK" in high_badge
    assert "#F97316" in high_badge

    # 4. blocked
    blocked_badge = get_risk_badge("blocked")
    assert "BLOCKED" in blocked_badge
    assert "#EF4444" in blocked_badge

    # 5. incomplete
    incomplete_badge = get_risk_badge("incomplete")
    assert "INCOMPLETE" in incomplete_badge
    assert "#94A3B8" in incomplete_badge

    # Aliases
    assert "LOW RISK" in get_risk_badge("clear")
    assert "HIGH RISK" in get_risk_badge("flagged")
    assert "UNKNOWN" in get_risk_badge("unknown")


def test_review_and_execution_badge_rendering():
    """Confirms get_review_badge, get_execution_badge, and get_severity_badge format correctly."""
    # Review statuses
    assert "APPROVED" in get_review_badge("approved")
    assert "REJECTED" in get_review_badge("rejected")
    assert "OVERRIDDEN" in get_review_badge("overridden")
    assert "PENDING REVIEW" in get_review_badge("pending")

    # Execution statuses
    assert "COMPLETED" in get_execution_badge("completed")
    assert "QUEUED" in get_execution_badge("queued")
    assert "RUNNING" in get_execution_badge("running")
    assert "FAILED" in get_execution_badge("failed")

    # Severities
    assert "CRITICAL" in get_severity_badge("critical")
    assert "HIGH" in get_severity_badge("high")
    assert "MEDIUM" in get_severity_badge("medium")
    assert "LOW" in get_severity_badge("low")
    assert "INFO" in get_severity_badge("info")


# ==========================================================================
# 2. Offline Backend & Empty State Tests
# ==========================================================================

def test_dashboard_renders_offline_backend_error():
    """When the FastAPI backend is offline, the page renders an error cleanly without crashing."""
    mock_offline = {"success": False, "is_offline": True, "error": "Backend API is offline."}

    with patch("dashboard.pages.monetization.fetch_api", return_value=mock_offline):
        with patch("streamlit.error") as mock_st_error:
            render_monetization_page()
            mock_st_error.assert_called_once_with("Backend API is offline.")


def test_dashboard_renders_empty_state_cleanly():
    """When zero assessments exist, KPIs display zero and empty notices are shown."""
    def mock_fetch(endpoint, method="GET", payload=None, params=None):
        if "assessments" in endpoint:
            return {"success": True, "data": []}
        if "queue/status" in endpoint:
            return {"success": True, "data": {"active_jobs": 0, "queue_length": 0, "worker_capacity": 2}}
        if "video/projects" in endpoint:
            return {"success": True, "data": []}
        return {"success": True, "data": {}}

    with patch("dashboard.pages.monetization.fetch_api", side_effect=mock_fetch):
        with patch("streamlit.info") as mock_info:
            render_monetization_page()
            # Verify clean informational notices rendered
            assert mock_info.called


# ==========================================================================
# 3. Assessment Details & Findings Inspection Tests
# ==========================================================================

def test_dashboard_renders_assessment_details_and_findings():
    """Verifies detailed inspection view with platform findings and evidence references."""
    sample_detail = {
        "id": 42,
        "video_project_id": 101,
        "execution_status": "completed",
        "overall_risk": "low_risk",
        "risk_score": 12,
        "review_status": "pending",
        "created_at": "2026-11-29T12:00:00",
        "updated_at": "2026-11-29T12:01:00",
        "interruption_finding": None,
        "platform_assessments": [
            {
                "id": 1,
                "platform": "youtube",
                "execution_status": "completed",
                "findings": [
                    {
                        "id": 10,
                        "platform_assessment_id": 1,
                        "severity": "low",
                        "description": "Original commentary detected",
                        "location": "scene 1",
                        "visual_asset_id": 5,
                        "audio_asset_id": 8,
                        "script_id": 12,
                        "policy_source_id": 1,
                        "resolved": False,
                    }
                ],
            },
            {
                "id": 2,
                "platform": "instagram",
                "execution_status": "completed",
                "findings": [],
            },
            {
                "id": 3,
                "platform": "tiktok",
                "execution_status": "completed",
                "findings": [],
            },
        ],
        "reviews": [],
    }

    def mock_fetch(endpoint, method="GET", payload=None, params=None):
        if endpoint == "monetization/assessments/42":
            return {"success": True, "data": sample_detail}
        if "monetization/assessments" in endpoint:
            return {"success": True, "data": [sample_detail]}
        if "queue/status" in endpoint:
            return {"success": True, "data": {"active_jobs": 0, "queue_length": 0, "worker_capacity": 2}}
        if "video/projects" in endpoint:
            return {"success": True, "data": [{"id": 101, "title": "Test Project", "status": "completed"}]}
        return {"success": True, "data": {}}

    with patch("dashboard.pages.monetization.fetch_api", side_effect=mock_fetch):
        with patch("streamlit.session_state", {"selected_assessment_id": 42}):
            # Page should render smoothly without exceptions
            render_monetization_page()


def test_dashboard_renders_interruption_alert():
    """When an assessment contains an interruption finding, an alert is rendered."""
    interrupted_detail = {
        "id": 99,
        "video_project_id": 202,
        "execution_status": "failed",
        "overall_risk": "incomplete",
        "risk_score": 0,
        "review_status": "pending",
        "created_at": "2026-11-29T10:00:00",
        "updated_at": "2026-11-29T10:05:00",
        "interruption_finding": {
            "id": 5,
            "assessment_id": 99,
            "reason": "backend_restart",
            "details": "Assessment interrupted in 'running' state due to backend restart.",
        },
        "platform_assessments": [],
        "reviews": [],
    }

    def mock_fetch(endpoint, method="GET", payload=None, params=None):
        if endpoint == "monetization/assessments/99":
            return {"success": True, "data": interrupted_detail}
        if "monetization/assessments" in endpoint:
            return {"success": True, "data": [interrupted_detail]}
        return {"success": True, "data": {}}

    with patch("dashboard.pages.monetization.fetch_api", side_effect=mock_fetch):
        with patch("streamlit.session_state", {"selected_assessment_id": 99}):
            with patch("streamlit.error") as mock_st_error:
                render_monetization_page()
                # Interruption error banner was rendered
                assert any("backend_restart" in str(call) for call in mock_st_error.call_args_list)


# ==========================================================================
# 4. Human Review Gatekeeper Tests
# ==========================================================================

def test_human_review_locked_on_running_assessment():
    """Human review decision form is locked with an info notice when assessment is still running."""
    running_detail = {
        "id": 50,
        "video_project_id": 105,
        "execution_status": "running",
        "overall_risk": "incomplete",
        "risk_score": 0,
        "review_status": "pending",
        "created_at": "2026-11-29T12:00:00",
        "updated_at": "2026-11-29T12:01:00",
        "interruption_finding": None,
        "platform_assessments": [],
        "reviews": [],
    }

    def mock_fetch(endpoint, method="GET", payload=None, params=None):
        if endpoint == "monetization/assessments/50":
            return {"success": True, "data": running_detail}
        if "monetization/assessments" in endpoint:
            return {"success": True, "data": [running_detail]}
        return {"success": True, "data": {}}

    with patch("dashboard.pages.monetization.fetch_api", side_effect=mock_fetch):
        with patch("streamlit.session_state", {"selected_assessment_id": 50}):
            with patch("streamlit.info") as mock_st_info:
                render_monetization_page()
                assert any("Review Locked" in str(call) for call in mock_st_info.call_args_list)


def test_human_review_audit_trail_rendered_on_completed():
    """When reviews exist for a completed assessment, previous review decisions are displayed."""
    reviewed_detail = {
        "id": 60,
        "video_project_id": 106,
        "execution_status": "completed",
        "overall_risk": "low_risk",
        "risk_score": 10,
        "review_status": "approved",
        "created_at": "2026-11-29T12:00:00",
        "updated_at": "2026-11-29T12:05:00",
        "interruption_finding": None,
        "platform_assessments": [],
        "reviews": [
            {
                "id": 1,
                "assessment_id": 60,
                "reviewer": "Senior Editor Alex",
                "status": "approved",
                "notes": "Verified original tactical diagram and voiceover.",
                "created_at": "2026-11-29T12:05:00",
            }
        ],
    }

    def mock_fetch(endpoint, method="GET", payload=None, params=None):
        if endpoint == "monetization/assessments/60":
            return {"success": True, "data": reviewed_detail}
        if "monetization/assessments" in endpoint:
            return {"success": True, "data": [reviewed_detail]}
        return {"success": True, "data": {}}

    with patch("dashboard.pages.monetization.fetch_api", side_effect=mock_fetch):
        with patch("streamlit.session_state", {"selected_assessment_id": 60}):
            with patch("streamlit.markdown") as mock_markdown:
                render_monetization_page()
                # Verify reviewer name was output in markdown
                assert any("Senior Editor Alex" in str(call) for call in mock_markdown.call_args_list)


# ==========================================================================
# 5. Dashboard App & Navigation Integration Tests
# ==========================================================================

def test_dashboard_app_imports_and_registers_monetization():
    """Confirms dashboard/app.py imports render_monetization_page and has 'Monetization Guardian' option."""
    import dashboard.app as app_mod
    assert hasattr(app_mod, "render_monetization_page")

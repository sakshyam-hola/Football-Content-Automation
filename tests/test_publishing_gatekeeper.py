"""
FootyFlow AI - Pre-Publishing Gatekeeper Tests (Phase 8 – Stage 2).
Covers:
1. Missing video project.
2. Missing rendered video output.
3. Incomplete video rendering (draft/rendering status).
4. Missing video file on disk.
5. Missing monetization assessment.
6. Incomplete monetization assessment execution.
7. Unreviewed monetization assessment (verifies low risk alone is NOT approval).
8. Rejected review decision.
9. Approved review decision.
10. Overridden blocked assessment (allowed with warning).
11. Blocked assessment without override.
12. Inactive / disconnected social account.
13. Wrong platform social account.
14. Mock account prohibited when PUBLISHING_MOCK_MODE=False.
15. Platform-specific metadata constraints (YouTube title length, IG caption, TikTok mode, scheduling).
"""

import os
import uuid
import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import patch

from backend.database import SessionLocal, init_db
from backend.models.script import Script
from backend.models.audio import AudioAsset
from backend.models.video import VideoProject, VideoOutput
from backend.models.monetization import (
    MonetizationAssessment,
    ExecutionStatus as MonetizationExecutionStatus,
    ReviewStatus,
    OverallRiskStatus,
)
from backend.models.publishing import (
    SocialAccount,
    AccountStatus,
    PublishingPlatform,
)
from backend.schemas.publishing import PublishingMetadata
from backend.services.publishing_gatekeeper import (
    PrePublishingGatekeeper,
    publishing_gatekeeper,
    CheckStatus,
)


@pytest.fixture(autouse=True)
def setup_database():
    init_db()


@pytest.fixture
def db_session():
    session = SessionLocal()
    yield session
    session.rollback()
    session.close()


@pytest.fixture
def ready_project_bundle(db_session, tmp_path):
    """
    Creates a fully approved, ready-to-publish project setup:
    - Script and AudioAsset
    - VideoProject with status='completed'
    - VideoOutput pointing to a real file on tmp_path
    - MonetizationAssessment with status='completed' and review_status='approved'
    - Connected SocialAccounts for YouTube, Instagram, and TikTok
    """
    # 1. Script
    script = Script(
        topic_id=1,
        title="Gatekeeper Test Story",
        hook="Test Hook",
        introduction="Intro",
        main_story="Main Story",
        conclusion="Conclusion",
        full_narration="Full narration content",
    )
    db_session.add(script)
    db_session.flush()

    # 2. Audio
    audio = AudioAsset(
        script_id=script.id,
        file_path="audio/test_gatekeeper.wav",
        mime_type="audio/wav",
        duration_sec=45.0,
    )
    db_session.add(audio)
    db_session.flush()

    # 3. Video Project
    project = VideoProject(
        title="Gatekeeper Test Video",
        script_id=script.id,
        audio_asset_id=audio.id,
        status="completed",
        approval_status="approved",
    )
    db_session.add(project)
    db_session.flush()

    # 4. Rendered Video File & Output Record
    dummy_video_file = tmp_path / f"video_{uuid.uuid4().hex[:6]}.mp4"
    dummy_video_file.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"fake_video_bytes" * 50)

    video_output = VideoOutput(
        project_id=project.id,
        file_path=str(dummy_video_file),
        resolution="1080x1920",
        aspect_ratio="9:16",
        fps=30,
        duration_sec=45.0,
        file_size_bytes=os.path.getsize(dummy_video_file),
        is_preview=0,
        approval_status="approved",
    )
    db_session.add(video_output)
    db_session.flush()

    # 5. Completed & Approved Monetization Assessment
    assessment = MonetizationAssessment(
        video_project_id=project.id,
        execution_status=MonetizationExecutionStatus.COMPLETED,
        overall_risk=OverallRiskStatus.LOW_RISK,
        risk_score=15,
        review_status=ReviewStatus.APPROVED,
    )
    db_session.add(assessment)
    db_session.flush()

    # 6. Connected Social Accounts
    yt_account = SocialAccount(
        platform=PublishingPlatform.YOUTUBE_SHORTS.value,
        platform_account_id=f"UC_{uuid.uuid4().hex[:8]}",
        account_name="Gatekeeper YT Channel",
        encrypted_access_token="v1:fake:token",
        account_status=AccountStatus.CONNECTED.value,
        is_mock=True,
    )
    ig_account = SocialAccount(
        platform=PublishingPlatform.INSTAGRAM_REELS.value,
        platform_account_id=f"ig_{uuid.uuid4().hex[:8]}",
        account_name="Gatekeeper IG Channel",
        encrypted_access_token="v1:fake:token",
        account_status=AccountStatus.CONNECTED.value,
        is_mock=True,
    )
    tt_account = SocialAccount(
        platform=PublishingPlatform.TIKTOK.value,
        platform_account_id=f"tt_{uuid.uuid4().hex[:8]}",
        account_name="Gatekeeper TT Channel",
        encrypted_access_token="v1:fake:token",
        account_status=AccountStatus.CONNECTED.value,
        is_mock=True,
    )
    db_session.add_all([yt_account, ig_account, tt_account])
    db_session.commit()

    return {
        "project": project,
        "output": video_output,
        "video_file": dummy_video_file,
        "assessment": assessment,
        "yt_account": yt_account,
        "ig_account": ig_account,
        "tt_account": tt_account,
    }


# ==========================================================================
# 1. Video Readiness Tests
# ==========================================================================

def test_gatekeeper_missing_video_project(db_session):
    """Evaluating a non-existent VideoProject ID fails immediately."""
    result = publishing_gatekeeper.evaluate(
        db=db_session,
        video_project_id=999999,
        platform="youtube_shorts",
    )
    assert result.allowed is False
    assert result.overall_status == "failed"
    assert any("does not exist" in err for err in result.errors)


def test_gatekeeper_missing_rendered_output(db_session, ready_project_bundle):
    """Project with no rendered video outputs cannot be authorized for publishing."""
    project = ready_project_bundle["project"]
    # Remove outputs
    for out in project.outputs:
        db_session.delete(out)
    db_session.commit()

    result = publishing_gatekeeper.evaluate(
        db=db_session,
        video_project_id=project.id,
        platform="youtube_shorts",
    )
    assert result.allowed is False
    assert any("No rendered video output found" in err for err in result.errors)


def test_gatekeeper_incomplete_rendering(db_session, ready_project_bundle):
    """Project in 'draft' or 'rendering' state fails readiness."""
    project = ready_project_bundle["project"]
    project.status = "rendering"
    db_session.commit()

    result = publishing_gatekeeper.evaluate(
        db=db_session,
        video_project_id=project.id,
        platform="youtube_shorts",
    )
    assert result.allowed is False
    assert any("status is 'rendering'" in err for err in result.errors)


def test_gatekeeper_missing_video_file_on_disk(db_session, ready_project_bundle):
    """If the file indicated by VideoOutput does not exist on disk, publishing is blocked."""
    output = ready_project_bundle["output"]
    output.file_path = "non_existent_folder/missing_video.mp4"
    db_session.commit()

    result = publishing_gatekeeper.evaluate(
        db=db_session,
        video_project_id=ready_project_bundle["project"].id,
        platform="youtube_shorts",
    )
    assert result.allowed is False
    assert any("not found on disk" in err for err in result.errors)


# ==========================================================================
# 2. Monetization Approval Tests
# ==========================================================================

def test_gatekeeper_missing_monetization_assessment(db_session, ready_project_bundle):
    """Projects without any MonetizationAssessment cannot be published."""
    project = ready_project_bundle["project"]
    for assess in project.monetization_assessments:
        db_session.delete(assess)
    db_session.commit()

    result = publishing_gatekeeper.evaluate(
        db=db_session,
        video_project_id=project.id,
        platform="youtube_shorts",
    )
    assert result.allowed is False
    assert any("No MonetizationAssessment found" in err for err in result.errors)


def test_gatekeeper_incomplete_assessment_execution(db_session, ready_project_bundle):
    """Monetization assessment still in RUNNING or QUEUED state blocks publishing."""
    assessment = ready_project_bundle["assessment"]
    assessment.execution_status = MonetizationExecutionStatus.RUNNING
    db_session.commit()

    result = publishing_gatekeeper.evaluate(
        db=db_session,
        video_project_id=ready_project_bundle["project"].id,
        platform="youtube_shorts",
    )
    assert result.allowed is False
    assert any("execution is not completed" in err for err in result.errors)


def test_gatekeeper_unreviewed_assessment_blocked_despite_low_risk(db_session, ready_project_bundle):
    """
    CRITICAL POLICY: A low risk score alone is NEVER approval.
    Unreviewed assessments with review_status=PENDING must be blocked.
    """
    assessment = ready_project_bundle["assessment"]
    assessment.overall_risk = OverallRiskStatus.LOW_RISK
    assessment.risk_score = 5
    assessment.review_status = ReviewStatus.PENDING
    db_session.commit()

    result = publishing_gatekeeper.evaluate(
        db=db_session,
        video_project_id=ready_project_bundle["project"].id,
        platform="youtube_shorts",
    )
    assert result.allowed is False
    assert any("pending human review" in err for err in result.errors)
    assert any("low risk score alone does not authorize" in err for err in result.errors)


def test_gatekeeper_rejected_review(db_session, ready_project_bundle):
    """Assessments marked REJECTED by human editor cannot be published."""
    assessment = ready_project_bundle["assessment"]
    assessment.review_status = ReviewStatus.REJECTED
    db_session.commit()

    result = publishing_gatekeeper.evaluate(
        db=db_session,
        video_project_id=ready_project_bundle["project"].id,
        platform="youtube_shorts",
    )
    assert result.allowed is False
    assert any("REJECTED during human review" in err for err in result.errors)


def test_gatekeeper_approved_assessment_succeeds(db_session, ready_project_bundle):
    """Fully completed and approved assessment passes gatekeeper."""
    metadata = PublishingMetadata(
        title="Valid Football Title",
        caption="A valid breakdown caption #Football",
        privacy_level="public",
    )
    result = publishing_gatekeeper.evaluate(
        db=db_session,
        video_project_id=ready_project_bundle["project"].id,
        platform="youtube_shorts",
        metadata=metadata,
    )
    assert result.allowed is True
    assert result.overall_status == "passed"
    assert len(result.errors) == 0


def test_gatekeeper_overridden_assessment_passes_with_warning(db_session, ready_project_bundle):
    """A BLOCKED assessment explicitly OVERRIDDEN by compliance editor is allowed with a warning."""
    assessment = ready_project_bundle["assessment"]
    assessment.overall_risk = OverallRiskStatus.BLOCKED
    assessment.risk_score = 88
    assessment.review_status = ReviewStatus.OVERRIDDEN
    db_session.commit()

    metadata = PublishingMetadata(
        title="Overridden Title",
        caption="Caption",
        privacy_level="public",
    )
    result = publishing_gatekeeper.evaluate(
        db=db_session,
        video_project_id=ready_project_bundle["project"].id,
        platform="youtube_shorts",
        metadata=metadata,
    )
    assert result.allowed is True
    assert result.overall_status == "warning"
    assert any("OVERRIDDEN" in w for w in result.warnings)


def test_gatekeeper_blocked_assessment_without_override_fails(db_session, ready_project_bundle):
    """A BLOCKED assessment approved without an explicit OVERRIDDEN status is rejected."""
    assessment = ready_project_bundle["assessment"]
    assessment.overall_risk = OverallRiskStatus.BLOCKED
    assessment.review_status = ReviewStatus.APPROVED  # cannot just approve a blocked project without override
    db_session.commit()

    result = publishing_gatekeeper.evaluate(
        db=db_session,
        video_project_id=ready_project_bundle["project"].id,
        platform="youtube_shorts",
    )
    assert result.allowed is False
    assert any("risk status 'BLOCKED'" in err for err in result.errors)


# ==========================================================================
# 3. Social Account Tests
# ==========================================================================

def test_gatekeeper_inactive_account(db_session, ready_project_bundle):
    """Social accounts in disconnected or expired status are rejected."""
    yt_account = ready_project_bundle["yt_account"]
    yt_account.account_status = AccountStatus.DISCONNECTED.value
    db_session.commit()

    result = publishing_gatekeeper.evaluate(
        db=db_session,
        video_project_id=ready_project_bundle["project"].id,
        platform="youtube_shorts",
        social_account_id=yt_account.id,
    )
    assert result.allowed is False
    assert any("not connected" in err for err in result.errors)


def test_gatekeeper_wrong_platform_account(db_session, ready_project_bundle):
    """Specifying a TikTok account for a YouTube Shorts publication is rejected."""
    tt_account = ready_project_bundle["tt_account"]

    result = publishing_gatekeeper.evaluate(
        db=db_session,
        video_project_id=ready_project_bundle["project"].id,
        platform="youtube_shorts",
        social_account_id=tt_account.id,
    )
    assert result.allowed is False
    assert any("belongs to platform 'tiktok', not requested platform 'youtube_shorts'" in err for err in result.errors)


def test_gatekeeper_mock_mode_isolation(db_session, ready_project_bundle):
    """When PUBLISHING_MOCK_MODE=False, mock accounts cannot be used."""
    yt_account = ready_project_bundle["yt_account"]
    assert yt_account.is_mock is True

    with patch("backend.config.settings.PUBLISHING_MOCK_MODE", False):
        result = publishing_gatekeeper.evaluate(
            db=db_session,
            video_project_id=ready_project_bundle["project"].id,
            platform="youtube_shorts",
            social_account_id=yt_account.id,
        )
        assert result.allowed is False
        assert any("Mock accounts are strictly prohibited" in err for err in result.errors)


# ==========================================================================
# 4. Platform-Specific Constraints Tests
# ==========================================================================

def test_gatekeeper_youtube_title_too_long(db_session, ready_project_bundle):
    """YouTube titles exceeding 100 characters fail gatekeeper."""
    metadata = PublishingMetadata(
        title="T" * 101,  # 101 characters
        caption="Valid description",
        privacy_level="public",
    )
    result = publishing_gatekeeper.evaluate(
        db=db_session,
        video_project_id=ready_project_bundle["project"].id,
        platform="youtube_shorts",
        metadata=metadata,
    )
    assert result.allowed is False
    assert any("YouTube Shorts title exceeds 100 characters" in err for err in result.errors)


def test_gatekeeper_instagram_caption_too_long(db_session, ready_project_bundle):
    """Instagram Reel captions exceeding 2200 characters fail gatekeeper."""
    metadata = PublishingMetadata(
        title="Valid Title",
        caption="A" * 2201,  # 2201 characters
        privacy_level="public",
    )
    result = publishing_gatekeeper.evaluate(
        db=db_session,
        video_project_id=ready_project_bundle["project"].id,
        platform="instagram_reels",
        metadata=metadata,
    )
    assert result.allowed is False
    assert any("Instagram Reel caption exceeds 2200 characters" in err for err in result.errors)


def test_gatekeeper_tiktok_invalid_mode(db_session, ready_project_bundle):
    """Unsupported TikTok post mode option fails gatekeeper."""
    metadata = PublishingMetadata(
        title="Valid TikTok",
        caption="Shorts caption",
        platform_options={"tiktok_post_mode": "invalid.mode"},
    )
    result = publishing_gatekeeper.evaluate(
        db=db_session,
        video_project_id=ready_project_bundle["project"].id,
        platform="tiktok",
        metadata=metadata,
    )
    assert result.allowed is False
    assert any("Invalid TikTok post mode 'invalid.mode'" in err for err in result.errors)


def test_gatekeeper_past_scheduling_rejected(db_session, ready_project_bundle):
    """Scheduling a job in the past is rejected."""
    past_time = datetime.now(timezone.utc) - timedelta(hours=2)
    metadata = PublishingMetadata(
        title="Valid Title",
        caption="Valid Caption",
    )
    result = publishing_gatekeeper.evaluate(
        db=db_session,
        video_project_id=ready_project_bundle["project"].id,
        platform="youtube_shorts",
        metadata=metadata,
        scheduled_at=past_time,
    )
    assert result.allowed is False
    assert any("must be in the future" in err for err in result.errors)

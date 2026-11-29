"""
Tests for Monetization Guardian DB models and schemas.
"""

import pytest
import uuid
from datetime import datetime, timezone
from sqlalchemy.exc import IntegrityError

from backend.database import SessionLocal
from backend.models import (
    VideoProject,
    Script,
    AudioAsset,
    VisualAsset,
    PolicySource,
    MonetizationAssessment,
    PlatformAssessment,
    MonetizationFinding,
    AssessmentReview,
    AssessmentInterruptionFinding,
)
from backend.models.monetization import ExecutionStatus, ReviewStatus, FindingSeverity, OverallRiskStatus

# Helper to create minimal related objects
@pytest.fixture(scope="function")
def db_session():
    session = SessionLocal()
    yield session
    session.rollback()
    session.close()

@pytest.fixture(scope="function")
def base_entities(db_session):
    # create minimal related records
    script = Script(topic_id=1, title="Test", hook="Hook", main_story="Story", conclusion="End", full_narration="Full")
    db_session.add(script)
    db_session.flush()
    audio = AudioAsset(script_id=script.id, file_path="audio.wav", mime_type="audio/wav")
    visual = VisualAsset(title="Logo", asset_type="image", file_path="logo.png")
    policy = PolicySource(
        name="TestPolicy",
        platform="youtube",
        category="monetization",
        url=f"http://example.com/policy_{uuid.uuid4().hex}"
    )
    db_session.add_all([audio, visual, policy])
    db_session.flush()
    project = VideoProject(title="Test Project", script_id=script.id, audio_asset_id=audio.id)
    db_session.add(project)
    db_session.flush()
    return {
        "script": script,
        "audio": audio,
        "visual": visual,
        "policy": policy,
        "project": project,
    }

def test_create_assessment_and_relationships(db_session, base_entities):
    proj = base_entities["project"]
    # Create assessment
    assess = MonetizationAssessment(
        video_project_id=proj.id,
        execution_status=ExecutionStatus.QUEUED,
        overall_risk=OverallRiskStatus.UNKNOWN,
        review_status=ReviewStatus.PENDING,
    )
    db_session.add(assess)
    db_session.flush()
    assert assess.id is not None
    # Platform assessment linked to assessment
    plat = PlatformAssessment(
        assessment_id=assess.id,
        platform="youtube_shorts",
        execution_status=ExecutionStatus.QUEUED,
    )
    db_session.add(plat)
    db_session.flush()
    assert plat.id is not None
    # Finding linked to platform assessment and assets
    find = MonetizationFinding(
        platform_assessment_id=plat.id,
        severity=FindingSeverity.HIGH,
        description="Potential copyright issue",
        visual_asset_id=base_entities["visual"].id,
        audio_asset_id=base_entities["audio"].id,
        script_id=base_entities["script"].id,
        policy_source_id=base_entities["policy"].id,
        location="scene 2",
    )
    db_session.add(find)
    db_session.flush()
    assert find.id is not None
    # Resolve finding
    find.resolved = True
    find.resolved_at = datetime.now(timezone.utc)
    find.resolution_notes = "Checked, safe"
    db_session.commit()
    refreshed = db_session.get(MonetizationFinding, find.id)
    assert refreshed.resolved is True
    assert refreshed.resolved_at is not None
    assert refreshed.resolution_notes == "Checked, safe"

def test_multiple_assessments_per_project(db_session, base_entities):
    proj = base_entities["project"]
    a1 = MonetizationAssessment(video_project_id=proj.id)
    a2 = MonetizationAssessment(video_project_id=proj.id)
    db_session.add_all([a1, a2])
    db_session.flush()
    assert a1.id != a2.id
    assert db_session.query(MonetizationAssessment).filter_by(video_project_id=proj.id).count() == 2

def test_multiple_platform_assessments(db_session, base_entities):
    proj = base_entities["project"]
    assess = MonetizationAssessment(video_project_id=proj.id)
    db_session.add(assess)
    db_session.flush()
    p1 = PlatformAssessment(assessment_id=assess.id, platform="youtube_shorts")
    p2 = PlatformAssessment(assessment_id=assess.id, platform="tiktok")
    db_session.add_all([p1, p2])
    db_session.flush()
    assert db_session.query(PlatformAssessment).filter_by(assessment_id=assess.id).count() == 2

def test_interruption_finding_uniqueness(db_session, base_entities):
    proj = base_entities["project"]
    assess = MonetizationAssessment(video_project_id=proj.id)
    db_session.add(assess)
    db_session.flush()
    int1 = AssessmentInterruptionFinding(assessment_id=assess.id, reason="timeout")
    db_session.add(int1)
    db_session.flush()
    # second insertion should violate unique constraint
    int2 = AssessmentInterruptionFinding(assessment_id=assess.id, reason="another")
    db_session.add(int2)
    with pytest.raises(IntegrityError):
        db_session.flush()

def test_enum_validation():
    # Ensure enum values can be instantiated correctly
    assert ExecutionStatus.RUNNING.value == "running"
    assert ReviewStatus.APPROVED.value == "approved"
    assert FindingSeverity.CRITICAL.value == "critical"
    assert OverallRiskStatus.CLEAR.value == "clear"

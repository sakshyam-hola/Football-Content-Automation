"""
FootyFlow AI - Monetization Guardian Agent & Queue Tests (Phase 7 – Stage 3).
Covers:
- MonetizationGuardianAgent execution & lifecycle
- Multi-platform assessment and finding persistence
- Agent registration and discovery
- Bounded worker queue and capacity rejection
- Exact-once permit lifecycle
- Startup recovery and idempotent interruption findings
- LLM failure isolation and deterministic findings preservation
- Telemetry status monitoring
"""

import pytest
import uuid
import time
import threading
from datetime import datetime, timezone, timedelta
from unittest.mock import patch, MagicMock

from backend.database import SessionLocal, init_db
from backend.models import (
    VideoProject,
    Script,
    AudioAsset,
    VisualAsset,
    StoryboardScene,
    ResearchTopic,
    PolicySource,
    PolicyRule,
)
from backend.models.monetization import (
    MonetizationAssessment,
    PlatformAssessment,
    MonetizationFinding,
    AssessmentInterruptionFinding,
    ExecutionStatus,
    OverallRiskStatus,
    ReviewStatus,
    FindingSeverity,
)
from backend.agents import AGENT_REGISTRY, get_agent_by_id
from backend.agents.monetization_agent import (
    MonetizationGuardianAgent,
    monetization_guardian_agent,
)
from backend.services.monetization_queue import (
    MonetizationWorkerQueue,
    MonetizationQueueFullException,
)
from backend.services.monetization_recovery import recover_interrupted_assessments


@pytest.fixture(scope="function")
def db_session():
    init_db()
    session = SessionLocal()
    yield session
    session.rollback()
    session.close()


@pytest.fixture(scope="function")
def sample_video_project(db_session):
    """Creates a complete valid VideoProject."""
    topic = ResearchTopic(
        title=f"Madrid Counter-Attack Analysis {uuid.uuid4().hex[:6]}",
        category="tactical_analysis",
        category_id="tactical_analysis",
        summary="Tactical analysis of Vinicius and Bellingham vertical transitions.",
        publication_date=datetime.now(timezone.utc) - timedelta(days=1),
        is_rumour=0,
        verification_status="verified_multi_source",
        sources=[{"name": "Marca", "url": "http://marca.com"}]
    )
    db_session.add(topic)
    db_session.flush()

    script = Script(
        topic_id=topic.id,
        title="Real Madrid's Deadly Transitions",
        hook="How did Ancelotti's Madrid dismantle the high press in 3 passes?",
        introduction="By isolating Bellingham in the half-space, Madrid broke the first line of pressure.",
        main_story="With Vinicius timing his sprint behind the inverted fullback, expected goals xg skyrocketed to 2.1 on vertical counter-attacks.",
        interesting_detail="Madrid completed 88% of long passes under direct pressure.",
        conclusion="Vertical football at its most lethal.",
        full_narration="How did Madrid dismantle the press? By isolating Bellingham in the half-space, Madrid broke the first line. With Vinicius timing his sprint behind the inverted fullback, expected goals xg skyrocketed to 2.1. Lethal transition.",
        duration_target_sec=45,
        word_count=48,
        is_rumour=0,
        sources=[{"name": "Marca", "url": "http://marca.com"}]
    )
    db_session.add(script)
    db_session.flush()

    audio = AudioAsset(
        script_id=script.id,
        narration_method="own_voice_recording",
        file_path="audio/madrid_voice.wav",
        mime_type="audio/wav",
        duration_sec=44.0
    )
    db_session.add(audio)
    db_session.flush()

    project = VideoProject(
        title="Madrid Tactical Short",
        script_id=script.id,
        audio_asset_id=audio.id,
        template_id=None
    )
    db_session.add(project)
    db_session.flush()

    visual = VisualAsset(
        title="Madrid Counter Formation",
        asset_type="pitch_diagram",
        file_path="graphics/madrid_pitch.png",
        mime_type="image/png",
        source_type="synthetic_generated",
        license_type="original_generated",
        verification_status="verified"
    )
    db_session.add(visual)
    db_session.flush()

    scene = StoryboardScene(
        project_id=project.id,
        scene_order=1,
        narration_text=script.hook,
        visual_description="2D tactical pitch arrows illustrating rapid vertical switch",
        asset_id=visual.id
    )
    db_session.add(scene)
    db_session.commit()

    return {
        "topic": topic,
        "script": script,
        "audio": audio,
        "project": project,
        "visual": visual,
        "scene": scene,
    }


# =====================================================================
# 1. Agent Registration & Metadata Tests
# =====================================================================

def test_agent_registration():
    """Confirms agent is registered in AGENT_REGISTRY and operational."""
    agent = get_agent_by_id("monetization_guardian")
    assert agent is not None
    assert isinstance(agent, MonetizationGuardianAgent)
    assert agent.is_placeholder is False
    assert agent.status.value == "ready"
    assert "Originality & creative depth analysis" in agent.capabilities[0]


# =====================================================================
# 2. Synchronous Process Assessment & Multi-Platform Persistence Tests
# =====================================================================

def test_process_assessment_lifecycle_and_platform_persistence(db_session, sample_video_project):
    """Executes process_assessment and checks full lifecycle state and platform findings."""
    project = sample_video_project["project"]
    agent = monetization_guardian_agent

    # Create assessment in queued state
    assessment = MonetizationAssessment(
        video_project_id=project.id,
        execution_status=ExecutionStatus.QUEUED,
        overall_risk=OverallRiskStatus.UNKNOWN,
        review_status=ReviewStatus.PENDING,
        risk_score=0
    )
    db_session.add(assessment)
    db_session.commit()
    db_session.refresh(assessment)

    # Process assessment
    completed = agent.process_assessment(
        assessment_id=assessment.id,
        project_id=project.id,
        db=db_session
    )

    assert completed.execution_status == ExecutionStatus.COMPLETED
    assert completed.overall_risk in [
        OverallRiskStatus.LOW_RISK,
        OverallRiskStatus.NEEDS_REVIEW,
        OverallRiskStatus.HIGH_RISK,
        OverallRiskStatus.BLOCKED,
        OverallRiskStatus.CLEAR,
        OverallRiskStatus.FLAGGED,
    ]
    assert completed.review_status == ReviewStatus.PENDING
    assert isinstance(completed.risk_score, int)

    # Verify platform isolation: 3 distinct PlatformAssessments
    plats = db_session.query(PlatformAssessment).filter_by(assessment_id=assessment.id).all()
    assert len(plats) == 3
    plat_names = {p.platform for p in plats}
    assert plat_names == {"youtube", "instagram", "tiktok"}

    for p in plats:
        assert p.execution_status == ExecutionStatus.COMPLETED
        # Verify findings were persisted and linked to this platform
        findings = db_session.query(MonetizationFinding).filter_by(platform_assessment_id=p.id).all()
        assert len(findings) > 0
        for f in findings:
            assert isinstance(f.severity, FindingSeverity)
            assert f.description is not None


# =====================================================================
# 3. BaseAgent execute() Interface Tests
# =====================================================================

def test_agent_execute_sync_action(db_session, sample_video_project):
    """Tests the BaseAgent execute() method with synchronous action."""
    project = sample_video_project["project"]
    agent = monetization_guardian_agent

    payload = {"action": "assess", "project_id": project.id, "async_mode": False}
    result = agent.execute(payload)

    assert result.status.value == "ready"
    assert "completed synchronously" in result.message
    assert result.data["video_project_id"] == project.id
    assert result.data["execution_status"] == "completed"


def test_agent_execute_status_action():
    """Tests status telemetry retrieval via execute()."""
    agent = monetization_guardian_agent
    result = agent.execute({"action": "status"})
    assert result.status.value == "ready"
    assert "worker_capacity" in result.data
    assert "queue_length" in result.data
    assert "active_jobs" in result.data


# =====================================================================
# 4. Bounded Queue & Rejection Tests
# =====================================================================

def test_worker_queue_bounded_capacity_rejection():
    """Tests that MonetizationWorkerQueue enforces max_queue_size and rejects excess jobs."""
    # Create isolated small queue: 1 worker, max queue 2
    small_queue = MonetizationWorkerQueue(max_workers=1, max_queue_size=2)
    started_event = threading.Event()
    block_event = threading.Event()

    def slow_worker(aid, pid, db):
        started_event.set()
        block_event.wait(timeout=5.0)

    try:
        # Submit 1st job (starts running on worker)
        small_queue.submit_assessment(1, 101, slow_worker)
        assert started_event.wait(timeout=2.0)

        # Submit 2nd job (pending in queue: 1/2)
        small_queue.submit_assessment(2, 102, slow_worker)
        # Submit 3rd job (pending in queue: 2/2)
        small_queue.submit_assessment(3, 103, slow_worker)

        # 4th job must exceed capacity and raise MonetizationQueueFullException
        with pytest.raises(MonetizationQueueFullException) as exc_info:
            small_queue.submit_assessment(4, 104, slow_worker)

        assert exc_info.value.status_code == 429
        assert "capacity reached" in exc_info.value.message
    finally:
        block_event.set()
        small_queue.shutdown(wait=True)


def test_worker_queue_permit_exact_once_lifecycle():
    """Verifies that pending permit is released when worker starts and active permit released on finish."""
    queue = MonetizationWorkerQueue(max_workers=2, max_queue_size=5)
    execution_done = threading.Event()

    def quick_worker(aid, pid, db):
        # When worker executes, pending_count should already be decremented
        assert queue.get_status()["active_jobs"] >= 1
        execution_done.set()

    queue.submit_assessment(10, 200, quick_worker)
    assert execution_done.wait(timeout=3.0)

    # Wait briefly for worker thread finally block to execute
    time.sleep(0.1)
    status = queue.get_status()
    assert status["queue_length"] == 0
    assert status["active_jobs"] == 0
    queue.shutdown(wait=True)


# =====================================================================
# 5. Startup Recovery & Idempotent Interruption Findings Tests
# =====================================================================

def test_restart_recovery_idempotent(db_session, sample_video_project):
    """Verifies that recover_interrupted_assessments marks queued/running as failed and adds finding idempotently."""
    project = sample_video_project["project"]

    # Create an assessment left in 'running' state
    interrupted1 = MonetizationAssessment(
        video_project_id=project.id,
        execution_status=ExecutionStatus.RUNNING,
        overall_risk=OverallRiskStatus.UNKNOWN,
        review_status=ReviewStatus.PENDING,
        risk_score=0
    )
    # Create an assessment left in 'queued' state
    interrupted2 = MonetizationAssessment(
        video_project_id=project.id,
        execution_status=ExecutionStatus.QUEUED,
        overall_risk=OverallRiskStatus.UNKNOWN,
        review_status=ReviewStatus.PENDING,
        risk_score=0
    )
    db_session.add_all([interrupted1, interrupted2])
    db_session.commit()

    # First recovery run
    res1 = recover_interrupted_assessments(db_session)
    assert res1["recovered_count"] >= 2
    assert interrupted1.id in res1["recovered_ids"]
    assert interrupted2.id in res1["recovered_ids"]

    # Verify both are now failed
    db_session.refresh(interrupted1)
    db_session.refresh(interrupted2)
    assert interrupted1.execution_status == ExecutionStatus.FAILED
    assert interrupted2.execution_status == ExecutionStatus.FAILED

    # Verify interruption findings were created
    finding1 = db_session.query(AssessmentInterruptionFinding).filter_by(assessment_id=interrupted1.id).first()
    assert finding1 is not None
    assert finding1.reason == "backend_restart"

    # Second recovery run (MUST be idempotent - no duplicate key errors)
    res2 = recover_interrupted_assessments(db_session)
    assert res2["recovered_count"] == 0


# =====================================================================
# 6. LLM Failure Isolation & Deterministic Integrity Tests
# =====================================================================

def test_process_assessment_with_llm_failure(db_session, sample_video_project):
    """When the LLM advisor throws an exception, assessment must complete with deterministic findings intact."""
    project = sample_video_project["project"]
    agent = monetization_guardian_agent

    assessment = MonetizationAssessment(
        video_project_id=project.id,
        execution_status=ExecutionStatus.QUEUED,
        overall_risk=OverallRiskStatus.UNKNOWN,
        review_status=ReviewStatus.PENDING,
        risk_score=0
    )
    db_session.add(assessment)
    db_session.commit()

    # Mock LLM advisor throwing an exception
    with patch.object(agent.monetization_llm_advisor, "generate_explanation", side_effect=RuntimeError("Ollama crashed")):
        completed = agent.process_assessment(
            assessment_id=assessment.id,
            project_id=project.id,
            db=db_session
        )

        assert completed.execution_status == ExecutionStatus.COMPLETED
        # Deterministic risk and score are preserved
        assert completed.risk_score >= 0
        assert completed.overall_risk in [
            OverallRiskStatus.LOW_RISK,
            OverallRiskStatus.NEEDS_REVIEW,
            OverallRiskStatus.HIGH_RISK,
            OverallRiskStatus.BLOCKED,
            OverallRiskStatus.CLEAR,
            OverallRiskStatus.FLAGGED,
        ]

        # Verify platform findings are all still persisted
        findings = db_session.query(MonetizationFinding).all()
        assert len(findings) > 0


# =====================================================================
# 7. Worker Failure Handling Tests
# =====================================================================

def test_process_assessment_handles_critical_failure(db_session, sample_video_project):
    """When an unhandled database or code error occurs, assessment is marked FAILED and re-raises."""
    project = sample_video_project["project"]
    agent = monetization_guardian_agent

    assessment = MonetizationAssessment(
        video_project_id=project.id,
        execution_status=ExecutionStatus.QUEUED,
        overall_risk=OverallRiskStatus.UNKNOWN,
        review_status=ReviewStatus.PENDING,
        risk_score=0
    )
    db_session.add(assessment)
    db_session.commit()

    # Mock originality_analyzer raising an unrecoverable exception
    with patch.object(agent.originality_analyzer, "analyze", side_effect=Exception("Database corruption")):
        with pytest.raises(Exception):
            agent.process_assessment(
                assessment_id=assessment.id,
                project_id=project.id,
                db=db_session
            )

        db_session.refresh(assessment)
        assert assessment.execution_status == ExecutionStatus.FAILED


# =====================================================================
# 8. Audit Verification Tests: Category Consistency, FKs, & Zero-Orphan Queue
# =====================================================================

def test_risk_category_mapping_consistency():
    """Confirms all approved risk categories map accurately to OverallRiskStatus and vice-versa."""
    from backend.models.monetization import map_risk_category_to_status, map_status_to_risk_category

    assert map_risk_category_to_status("low_risk") == OverallRiskStatus.LOW_RISK
    assert map_risk_category_to_status("needs_review") == OverallRiskStatus.NEEDS_REVIEW
    assert map_risk_category_to_status("high_risk") == OverallRiskStatus.HIGH_RISK
    assert map_risk_category_to_status("blocked") == OverallRiskStatus.BLOCKED
    assert map_risk_category_to_status("incomplete") == OverallRiskStatus.INCOMPLETE

    # Backward compatibility aliases
    assert map_risk_category_to_status("clear") == OverallRiskStatus.CLEAR
    assert map_risk_category_to_status("flagged") == OverallRiskStatus.FLAGGED

    # Reverse mapping
    assert map_status_to_risk_category(OverallRiskStatus.LOW_RISK) == "low_risk"
    assert map_status_to_risk_category(OverallRiskStatus.NEEDS_REVIEW) == "needs_review"
    assert map_status_to_risk_category(OverallRiskStatus.HIGH_RISK) == "high_risk"
    assert map_status_to_risk_category(OverallRiskStatus.BLOCKED) == "blocked"
    assert map_status_to_risk_category(OverallRiskStatus.INCOMPLETE) == "incomplete"


def test_finding_foreign_key_sanitization(db_session, sample_video_project):
    """Verifies that invalid or unrelated asset foreign keys are sanitized to None and cannot be persisted."""
    project = sample_video_project["project"]
    agent = monetization_guardian_agent

    assessment = MonetizationAssessment(
        video_project_id=project.id,
        execution_status=ExecutionStatus.QUEUED,
        overall_risk=OverallRiskStatus.INCOMPLETE,
        review_status=ReviewStatus.PENDING,
        risk_score=0,
    )
    db_session.add(assessment)
    db_session.commit()

    # Mock copyright risk analyzer to inject malicious/invalid foreign keys
    malicious_finding = {
        "severity": "high",
        "description": "Asset with invalid references",
        "visual_asset_id": 999999,  # Non-existent visual asset
        "audio_asset_id": -5,       # Invalid negative audio asset
        "script_id": 888888,        # Non-existent script
        "policy_source_id": "abc",  # Malformed string policy ID
        "location": "scene 1",
    }

    with patch.object(agent.copyright_risk_analyzer, "analyze", return_value={"findings": [malicious_finding]}):
        completed = agent.process_assessment(
            assessment_id=assessment.id,
            project_id=project.id,
            db=db_session,
        )

        assert completed.execution_status == ExecutionStatus.COMPLETED

        # Check persisted findings in DB
        persisted = (
            db_session.query(MonetizationFinding)
            .join(PlatformAssessment)
            .filter(
                PlatformAssessment.assessment_id == assessment.id,
                MonetizationFinding.description == "Asset with invalid references",
            )
            .all()
        )
        assert len(persisted) > 0
        for f in persisted:
            assert f.visual_asset_id is None
            assert f.audio_asset_id is None
            assert f.script_id is None
            assert f.policy_source_id is None


def test_enqueue_queue_full_leaves_no_orphaned_records(db_session, sample_video_project):
    """Verifies that when queue capacity is reached, no orphaned QUEUED assessments are created."""
    project = sample_video_project["project"]
    agent = MonetizationGuardianAgent()
    # Mock worker queue with max_queue_size = 0 to trigger immediate rejection
    small_queue = MonetizationWorkerQueue(max_workers=1, max_queue_size=0)
    agent.worker_queue = small_queue

    initial_assessment_count = db_session.query(MonetizationAssessment).count()

    with pytest.raises(MonetizationQueueFullException):
        agent.enqueue_assessment(project.id, db_session)

    # Post-condition: no new assessment rows in DB
    final_assessment_count = db_session.query(MonetizationAssessment).count()
    assert final_assessment_count == initial_assessment_count

    # Post-condition: queue permit count is 0 (exact-once release)
    assert small_queue.get_status()["queue_length"] == 0
    small_queue.shutdown(wait=False)


# =====================================================================
# 9. Targeted Shutdown & Lifecycle Safety Tests
# =====================================================================

def test_shutdown_rejects_new_jobs_and_reservations(db_session, sample_video_project):
    """Verifies that after shutdown, new permits and submissions are rejected with RuntimeError."""
    queue = MonetizationWorkerQueue(max_workers=1, max_queue_size=5)
    queue.shutdown(wait=False)

    # 1. Direct permit reservation must raise RuntimeError
    with pytest.raises(RuntimeError, match="MonetizationWorkerQueue has been shut down"):
        queue.reserve_permit()

    # 2. Direct task submission must raise RuntimeError
    with pytest.raises(RuntimeError, match="MonetizationWorkerQueue has been shut down"):
        queue.submit_assessment(1, 1, lambda aid, pid, db: None)

    # 3. Agent enqueue must reject cleanly without writing to DB
    agent = MonetizationGuardianAgent()
    agent.worker_queue = queue
    project = sample_video_project["project"]
    initial_count = db_session.query(MonetizationAssessment).count()

    with pytest.raises(RuntimeError, match="MonetizationWorkerQueue has been shut down"):
        agent.enqueue_assessment(project.id, db_session)

    final_count = db_session.query(MonetizationAssessment).count()
    assert final_count == initial_count


def test_shutdown_wait_false_non_blocking_and_allows_active_worker_to_complete():
    """Confirms shutdown(wait=False) returns immediately and does not terminate active worker."""
    queue = MonetizationWorkerQueue(max_workers=1, max_queue_size=5)
    worker_started = threading.Event()
    worker_finished = threading.Event()
    release_worker = threading.Event()

    def active_worker(aid, pid, db):
        worker_started.set()
        release_worker.wait(timeout=3.0)
        worker_finished.set()

    # Submit task and wait for it to be actively running
    queue.submit_assessment(99, 999, active_worker)
    assert worker_started.wait(timeout=2.0)

    # shutdown(wait=False) must return immediately without waiting for worker
    t0 = time.time()
    queue.shutdown(wait=False)
    shutdown_duration = time.time() - t0
    assert shutdown_duration < 0.5, "shutdown(wait=False) blocked the caller!"

    # Active worker is NOT forcibly killed; when unblocked, it finishes cleanly
    release_worker.set()
    assert worker_finished.wait(timeout=2.0), "Worker did not complete after shutdown!"
    time.sleep(0.1)
    assert queue.get_status()["active_jobs"] == 0


def test_shutdown_cancelled_pending_job_recovered_on_restart(db_session, sample_video_project):
    """Verifies that assessments left in QUEUED or RUNNING at shutdown are recovered on startup."""
    project = sample_video_project["project"]

    # Assessment enqueued right before sudden termination
    queued_assessment = MonetizationAssessment(
        video_project_id=project.id,
        execution_status=ExecutionStatus.QUEUED,
        overall_risk=OverallRiskStatus.INCOMPLETE,
        review_status=ReviewStatus.PENDING,
        risk_score=0,
    )
    # Assessment executing when sudden termination occurs
    running_assessment = MonetizationAssessment(
        video_project_id=project.id,
        execution_status=ExecutionStatus.RUNNING,
        overall_risk=OverallRiskStatus.INCOMPLETE,
        review_status=ReviewStatus.PENDING,
        risk_score=0,
    )
    db_session.add_all([queued_assessment, running_assessment])
    db_session.commit()

    # Emulate startup recovery running on next backend launch
    result = recover_interrupted_assessments(db_session)
    assert queued_assessment.id in result["recovered_ids"]
    assert running_assessment.id in result["recovered_ids"]

    db_session.refresh(queued_assessment)
    db_session.refresh(running_assessment)
    assert queued_assessment.execution_status == ExecutionStatus.FAILED
    assert running_assessment.execution_status == ExecutionStatus.FAILED

    # Interruption findings created with reason="backend_restart"
    q_finding = db_session.query(AssessmentInterruptionFinding).filter_by(assessment_id=queued_assessment.id).first()
    r_finding = db_session.query(AssessmentInterruptionFinding).filter_by(assessment_id=running_assessment.id).first()
    assert q_finding is not None and q_finding.reason == "backend_restart"
    assert r_finding is not None and r_finding.reason == "backend_restart"

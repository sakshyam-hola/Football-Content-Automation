"""Phase 8 Stage 3A publishing queue database foundation tests."""

import os
import uuid

import pytest
from sqlalchemy import create_engine, inspect, text

from backend.database import Base, SessionLocal, init_db
from backend.database import _migrate_publishing_columns
from backend.models.audio import AudioAsset
from backend.models.publishing import (
    AccountStatus,
    JobExecutionStatus,
    PlatformPublication,
    PublicationStatus,
    PublishingAuditEvent,
    PublishingGatekeeperSnapshot,
    PublishingJob,
    PublishingPlatform,
    SocialAccount,
)
from backend.models.script import Script
from backend.models.video import VideoProject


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
def sample_project(db_session):
    script = Script(
        topic_id=1,
        title=f"Stage 3A {uuid.uuid4().hex[:8]}",
        hook="Hook",
        introduction="Introduction",
        main_story="Main story",
        conclusion="Conclusion",
        full_narration="Full narration",
    )
    db_session.add(script)
    db_session.flush()

    audio = AudioAsset(
        script_id=script.id,
        file_path="audio/stage3a.wav",
        mime_type="audio/wav",
        duration_sec=30.0,
    )
    db_session.add(audio)
    db_session.flush()

    project = VideoProject(
        title="Stage 3A Publishing Project",
        script_id=script.id,
        audio_asset_id=audio.id,
        status="completed",
        approval_status="approved",
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)
    return project


def test_publishing_job_queue_attempt_and_lease_fields(db_session, sample_project):
    job = PublishingJob(
        video_project_id=sample_project.id,
        requested_by="stage3a-test",
        execution_status=JobExecutionStatus.QUEUED.value,
        attempt_count=0,
        max_attempts=5,
        idempotency_key=f"stage3a-job-{uuid.uuid4().hex}",
    )
    db_session.add(job)
    db_session.commit()

    assert job.attempt_count == 0
    assert job.max_attempts == 5
    assert job.next_attempt_at is None
    assert job.last_attempt_at is None
    assert job.worker_id is None
    assert job.lease_expires_at is None
    assert job.safe_error_summary is None


def test_platform_publication_attempt_fields(db_session, sample_project):
    job = PublishingJob(
        video_project_id=sample_project.id,
        requested_by="stage3a-test",
        idempotency_key=f"stage3a-platform-{uuid.uuid4().hex}",
    )
    db_session.add(job)
    db_session.flush()

    publication = PlatformPublication(
        publishing_job_id=job.id,
        platform=PublishingPlatform.YOUTUBE_SHORTS.value,
        publication_status=PublicationStatus.PENDING.value,
        attempt_count=0,
        max_attempts=4,
    )
    db_session.add(publication)
    db_session.commit()

    assert publication.attempt_count == 0
    assert publication.max_attempts == 4
    assert publication.next_attempt_at is None
    assert publication.last_attempt_at is None
    assert publication.safe_error_summary is None


def test_gatekeeper_snapshot_persistence_and_relationship(db_session, sample_project):
    job = PublishingJob(
        video_project_id=sample_project.id,
        requested_by="stage3a-test",
        idempotency_key=f"stage3a-snapshot-{uuid.uuid4().hex}",
    )
    db_session.add(job)
    db_session.flush()

    snapshot = PublishingGatekeeperSnapshot(
        publishing_job_id=job.id,
        video_project_id=sample_project.id,
        platform=PublishingPlatform.YOUTUBE_SHORTS.value,
        allowed=True,
        overall_status="passed",
        result={"errors": [], "warnings": [], "checks": [{"name": "video_ready", "status": "passed"}]},
        metadata_hash="a" * 64,
    )
    db_session.add(snapshot)
    db_session.commit()

    assert snapshot.evaluated_at is not None
    assert snapshot.allowed is True
    assert job.gatekeeper_snapshots[0].id == snapshot.id
    assert snapshot.video_project.id == sample_project.id


def test_audit_event_relationship_is_credential_safe(db_session, sample_project):
    job = PublishingJob(
        video_project_id=sample_project.id,
        requested_by="stage3a-test",
        idempotency_key=f"stage3a-audit-{uuid.uuid4().hex}",
    )
    db_session.add(job)
    db_session.flush()

    publication = PlatformPublication(
        publishing_job_id=job.id,
        platform=PublishingPlatform.TIKTOK.value,
        publication_status=PublicationStatus.FAILED.value,
        platform_error_code="MOCK_RATE_LIMIT",
    )
    db_session.add(publication)
    db_session.flush()

    event = PublishingAuditEvent(
        publishing_job_id=job.id,
        platform_publication_id=publication.id,
        video_project_id=sample_project.id,
        event_type="platform_dispatch_failed",
        actor="stage3a-test",
        details={"provider_error_code": "MOCK_RATE_LIMIT", "retryable": True},
    )
    db_session.add(event)
    db_session.commit()

    assert event.created_at is not None
    assert event.details["provider_error_code"] == "MOCK_RATE_LIMIT"
    assert "access_token" not in event.details
    assert "refresh_token" not in event.details
    assert job.audit_events[0].id == event.id
    assert publication.audit_events[0].id == event.id


def test_migration_adds_columns_and_preserves_existing_publishing_rows(tmp_path):
    database_path = tmp_path / "legacy_publishing.db"
    engine = create_engine(f"sqlite:///{database_path}")

    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE publishing_jobs (
                id INTEGER PRIMARY KEY,
                video_project_id INTEGER NOT NULL,
                requested_by VARCHAR(255) NOT NULL,
                execution_status VARCHAR(50) NOT NULL,
                scheduled_at DATETIME,
                started_at DATETIME,
                completed_at DATETIME,
                error_message TEXT,
                idempotency_key VARCHAR(128) NOT NULL UNIQUE,
                created_at DATETIME NOT NULL,
                updated_at DATETIME NOT NULL
            )
        """))
        conn.execute(text("""
            CREATE TABLE platform_publications (
                id INTEGER PRIMARY KEY,
                publishing_job_id INTEGER NOT NULL,
                social_account_id INTEGER,
                platform VARCHAR(50) NOT NULL,
                platform_post_id VARCHAR(255),
                published_url VARCHAR(1000),
                publication_status VARCHAR(50) NOT NULL,
                platform_error_code VARCHAR(100),
                platform_error_message TEXT,
                created_at DATETIME NOT NULL,
                updated_at DATETIME NOT NULL
            )
        """))
        conn.execute(text("""
            INSERT INTO publishing_jobs (
                id, video_project_id, requested_by, execution_status,
                idempotency_key, created_at, updated_at
            ) VALUES (
                41, 7, 'legacy-editor', 'completed',
                'legacy-idempotency-key', '2026-01-01 00:00:00', '2026-01-01 00:00:00'
            )
        """))
        conn.execute(text("""
            INSERT INTO platform_publications (
                id, publishing_job_id, platform, publication_status,
                platform_post_id, published_url, created_at, updated_at
            ) VALUES (
                51, 41, 'youtube_shorts', 'published',
                'legacy-post-id', 'https://youtube.example/legacy-post-id',
                '2026-01-01 00:00:00', '2026-01-01 00:00:00'
            )
        """))

    _migrate_publishing_columns(engine)

    inspector = inspect(engine)
    job_columns = {column["name"] for column in inspector.get_columns("publishing_jobs")}
    publication_columns = {column["name"] for column in inspector.get_columns("platform_publications")}

    assert {"attempt_count", "max_attempts", "next_attempt_at", "worker_id", "lease_expires_at", "safe_error_summary"}.issubset(job_columns)
    assert {"attempt_count", "max_attempts", "next_attempt_at", "last_attempt_at", "safe_error_summary"}.issubset(publication_columns)

    with engine.connect() as conn:
        job = conn.execute(text(
            "SELECT execution_status, idempotency_key, attempt_count, max_attempts "
            "FROM publishing_jobs WHERE id = 41"
        )).mappings().one()
        publication = conn.execute(text(
            "SELECT publication_status, platform_post_id, published_url, attempt_count, max_attempts "
            "FROM platform_publications WHERE id = 51"
        )).mappings().one()

    assert job["execution_status"] == "completed"
    assert job["idempotency_key"] == "legacy-idempotency-key"
    assert job["attempt_count"] == 0
    assert job["max_attempts"] == 3
    assert publication["publication_status"] == "published"
    assert publication["platform_post_id"] == "legacy-post-id"
    assert publication["published_url"] == "https://youtube.example/legacy-post-id"
    assert publication["attempt_count"] == 0
    assert publication["max_attempts"] == 3


def test_job_idempotency_constraint_remains(db_session, sample_project):
    key = f"stage3a-idempotent-{uuid.uuid4().hex}"
    first = PublishingJob(
        video_project_id=sample_project.id,
        requested_by="first-editor",
        idempotency_key=key,
    )
    db_session.add(first)
    db_session.commit()

    duplicate = PublishingJob(
        video_project_id=sample_project.id,
        requested_by="second-editor",
        idempotency_key=key,
    )
    db_session.add(duplicate)

    from sqlalchemy.exc import IntegrityError

    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_published_record_deletion_safeguard_remains(db_session, sample_project):
    job = PublishingJob(
        video_project_id=sample_project.id,
        requested_by="stage3a-test",
        idempotency_key=f"stage3a-preserve-{uuid.uuid4().hex}",
    )
    db_session.add(job)
    db_session.flush()

    publication = PlatformPublication(
        publishing_job_id=job.id,
        platform=PublishingPlatform.INSTAGRAM_REELS.value,
        publication_status=PublicationStatus.PUBLISHED.value,
        platform_post_id="stage3a-published-post",
        published_url="https://mock.example.com/reel/stage3a-published-post",
    )
    db_session.add(publication)
    db_session.commit()

    db_session.delete(publication)
    with pytest.raises(ValueError, match="Cannot delete completed PlatformPublication"):
        db_session.commit()
    db_session.rollback()

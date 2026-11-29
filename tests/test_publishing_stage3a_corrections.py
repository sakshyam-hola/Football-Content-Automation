"""Phase 8 Stage 3A correction coverage."""

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from backend.database import SessionLocal, _migrate_publishing_columns, init_db
from backend.database import engine as app_engine
from backend.models.publishing import (
    PlatformPublication,
    PublicationStatus,
    PublishingAuditEvent,
    PublishingGatekeeperSnapshot,
    PublishingJob,
    PublishingPlatform,
)
from backend.models.script import Script
from backend.models.audio import AudioAsset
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
def ready_project(db_session):
    script = Script(
        topic_id=1,
        title=f"Correction Test {uuid.uuid4().hex[:8]}",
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
        file_path="audio/correction_test.wav",
        mime_type="audio/wav",
        duration_sec=30.0,
    )
    db_session.add(audio)
    db_session.flush()

    project = VideoProject(
        title="Stage 3A Correction Project",
        script_id=script.id,
        audio_asset_id=audio.id,
        status="completed",
        approval_status="approved",
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)
    return project


def test_fresh_database_server_defaults(db_session, ready_project):
    key = f"default-{uuid.uuid4().hex}"
    db_session.execute(text("""
        INSERT INTO publishing_jobs (
            video_project_id, requested_by, execution_status,
            idempotency_key, created_at, updated_at
        ) VALUES (
            :video_project_id, 'raw-insert', 'queued',
            :idempotency_key, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
        )
    """), {"video_project_id": ready_project.id, "idempotency_key": key})
    db_session.commit()

    row = db_session.execute(text("""
        SELECT attempt_count, max_attempts
        FROM publishing_jobs
        WHERE idempotency_key = :idempotency_key
    """), {"idempotency_key": key}).mappings().one()

    assert row["attempt_count"] == 0
    assert row["max_attempts"] == 3


def test_fresh_database_platform_server_defaults(db_session, ready_project):
    job = PublishingJob(
        video_project_id=ready_project.id,
        requested_by="correction-test",
        idempotency_key=f"platform-default-{uuid.uuid4().hex}",
    )
    db_session.add(job)
    db_session.flush()

    db_session.execute(text("""
        INSERT INTO platform_publications (
            publishing_job_id, platform, publication_status,
            created_at, updated_at
        ) VALUES (
            :job_id, 'youtube_shorts', 'pending',
            CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
        )
    """), {"job_id": job.id})
    db_session.commit()

    row = db_session.execute(text("""
        SELECT attempt_count, max_attempts
        FROM platform_publications
        WHERE publishing_job_id = :job_id
    """), {"job_id": job.id}).mappings().one()

    assert row["attempt_count"] == 0
    assert row["max_attempts"] == 3


def test_fresh_database_attempt_constraints(db_session, ready_project):
    with pytest.raises(IntegrityError):
        db_session.execute(text("""
            INSERT INTO publishing_jobs (
                video_project_id, requested_by, execution_status,
                attempt_count, max_attempts, idempotency_key,
                created_at, updated_at
            ) VALUES (
                :project_id, 'invalid', 'queued', -1, 3,
                :key, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
        """), {"project_id": ready_project.id, "key": f"negative-{uuid.uuid4().hex}"})
    db_session.rollback()

    with pytest.raises(IntegrityError):
        db_session.execute(text("""
            INSERT INTO publishing_jobs (
                video_project_id, requested_by, execution_status,
                attempt_count, max_attempts, idempotency_key,
                created_at, updated_at
            ) VALUES (
                :project_id, 'invalid', 'queued', 4, 3,
                :key, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
        """), {"project_id": ready_project.id, "key": f"over-limit-{uuid.uuid4().hex}"})
    db_session.rollback()


def test_fresh_database_lease_consistency_constraint(db_session, ready_project):
    with pytest.raises(IntegrityError):
        db_session.execute(text("""
            INSERT INTO publishing_jobs (
                video_project_id, requested_by, execution_status,
                worker_id, lease_expires_at, idempotency_key,
                created_at, updated_at
            ) VALUES (
                :project_id, 'invalid', 'running',
                'worker-a', NULL, :key,
                CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
        """), {"project_id": ready_project.id, "key": f"partial-worker-{uuid.uuid4().hex}"})
    db_session.rollback()

    now = datetime.now(timezone.utc)
    job = PublishingJob(
        video_project_id=ready_project.id,
        requested_by="valid-lease",
        execution_status="running",
        worker_id="worker-a",
        lease_expires_at=now + timedelta(minutes=5),
        idempotency_key=f"valid-lease-{uuid.uuid4().hex}",
    )
    db_session.add(job)
    db_session.commit()

    assert job.worker_id == "worker-a"
    assert job.lease_expires_at.tzinfo is not None


def test_scheduled_queue_index_exists():
    inspector = inspect(app_engine)
    job_indexes = {index["name"]: index for index in inspector.get_indexes("publishing_jobs")}
    publication_indexes = {index["name"]: index for index in inspector.get_indexes("platform_publications")}

    assert "ix_publishing_jobs_scheduled_queue" in job_indexes
    assert job_indexes["ix_publishing_jobs_scheduled_queue"]["column_names"] == [
        "execution_status", "scheduled_at", "next_attempt_at", "lease_expires_at"
    ]
    assert "ix_platform_publications_retry" in publication_indexes
    assert "ix_platform_publications_next_attempt_at" not in publication_indexes


def test_sqlite_foreign_key_enforcement(db_session):
    pragma = db_session.connection().exec_driver_sql("PRAGMA foreign_keys").scalar()
    assert pragma == 1

    with pytest.raises(IntegrityError):
        db_session.execute(text("""
            INSERT INTO platform_publications (
                publishing_job_id, platform, publication_status,
                created_at, updated_at
            ) VALUES (
                99999999, 'youtube_shorts', 'pending',
                CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
        """))
    db_session.rollback()


def test_utc_timestamp_round_trip(db_session, ready_project):
    aware = datetime.now(timezone.utc).replace(microsecond=123456)
    job = PublishingJob(
        video_project_id=ready_project.id,
        requested_by="utc-test",
        scheduled_at=aware,
        next_attempt_at=aware + timedelta(minutes=1),
        lease_expires_at=aware + timedelta(minutes=5),
        worker_id="worker-utc",
        idempotency_key=f"utc-{uuid.uuid4().hex}",
    )
    db_session.add(job)
    db_session.flush()

    event = PublishingAuditEvent(
        publishing_job_id=job.id,
        video_project_id=ready_project.id,
        event_type="utc_check",
        details={"result": "aware"},
    )
    db_session.add(event)
    db_session.commit()
    db_session.expire_all()

    restored_job = db_session.get(PublishingJob, job.id)
    restored_event = db_session.get(PublishingAuditEvent, event.id)

    for value in (
        restored_job.scheduled_at,
        restored_job.next_attempt_at,
        restored_job.lease_expires_at,
        restored_event.created_at,
    ):
        assert value.tzinfo is not None
        assert value.utcoffset() == timedelta(0)


def test_idempotency_uniqueness(db_session, ready_project):
    key = f"unique-{uuid.uuid4().hex}"
    db_session.add(PublishingJob(
        video_project_id=ready_project.id,
        requested_by="first",
        idempotency_key=key,
    ))
    db_session.commit()

    db_session.add(PublishingJob(
        video_project_id=ready_project.id,
        requested_by="second",
        idempotency_key=key,
    ))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_repeated_legacy_migration_is_safe_and_preserves_rows(tmp_path):
    from sqlalchemy import create_engine

    db_path = tmp_path / "repeat-migration.db"
    temp_engine = create_engine(f"sqlite:///{db_path}")

    with temp_engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE video_projects (id INTEGER PRIMARY KEY)
        """))
        conn.execute(text("""
            CREATE TABLE social_accounts (id INTEGER PRIMARY KEY)
        """))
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
        conn.execute(text("INSERT INTO video_projects(id) VALUES (7)"))
        conn.execute(text("""
            INSERT INTO publishing_jobs (
                id, video_project_id, requested_by, execution_status,
                idempotency_key, created_at, updated_at
            ) VALUES (
                41, 7, 'legacy', 'completed', 'legacy-key',
                '2026-01-01 00:00:00', '2026-01-01 00:00:00'
            )
        """))
        conn.execute(text("""
            INSERT INTO platform_publications (
                id, publishing_job_id, social_account_id, platform,
                platform_post_id, published_url, publication_status,
                platform_error_code, platform_error_message,
                created_at, updated_at
            ) VALUES (
                51, 41, NULL, 'youtube_shorts', 'legacy-post',
                'https://example.com/legacy', 'published', NULL, NULL,
                '2026-01-01 00:00:00', '2026-01-01 00:00:00'
            )
        """))

    _migrate_publishing_columns(temp_engine)
    _migrate_publishing_columns(temp_engine)

    inspector = inspect(temp_engine)
    job_columns = {column["name"] for column in inspector.get_columns("publishing_jobs")}
    publication_columns = {column["name"] for column in inspector.get_columns("platform_publications")}

    assert {"attempt_count", "max_attempts", "worker_id", "lease_expires_at", "next_attempt_at"}.issubset(job_columns)
    assert {"attempt_count", "max_attempts", "next_attempt_at", "last_attempt_at"}.issubset(publication_columns)

    job_foreign_keys = inspector.get_foreign_keys("publishing_jobs")
    publication_foreign_keys = inspector.get_foreign_keys("platform_publications")
    assert any(fk["constrained_columns"] == ["video_project_id"] for fk in job_foreign_keys)
    assert any(fk["constrained_columns"] == ["social_account_id"] and fk["options"].get("ondelete") == "SET NULL" for fk in publication_foreign_keys)

    with temp_engine.connect() as conn:
        conn.exec_driver_sql("PRAGMA foreign_keys=ON")
        job = conn.execute(text("SELECT execution_status, idempotency_key, attempt_count, max_attempts FROM publishing_jobs WHERE id=41")).mappings().one()
        publication = conn.execute(text("SELECT publication_status, platform_post_id, published_url, attempt_count, max_attempts FROM platform_publications WHERE id=51")).mappings().one()

    assert job == {"execution_status": "completed", "idempotency_key": "legacy-key", "attempt_count": 0, "max_attempts": 3}
    assert publication == {
        "publication_status": "published",
        "platform_post_id": "legacy-post",
        "published_url": "https://example.com/legacy",
        "attempt_count": 0,
        "max_attempts": 3,
    }

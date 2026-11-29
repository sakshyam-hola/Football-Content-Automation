"""
FootyFlow AI - Database Engine and Session Management
SQLite with SQLAlchemy 2.0 connection lifecycle and additive schema migrations.
"""
import logging

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from backend.config import settings

logger = logging.getLogger("FootyFlow.Database")

connect_args = {"check_same_thread": False} if settings.resolved_database_url.startswith("sqlite") else {}

engine = create_engine(
    settings.resolved_database_url,
    connect_args=connect_args,
    echo=False,
    pool_pre_ping=True,
)


@event.listens_for(engine, "connect")
def enable_sqlite_foreign_keys(dbapi_connection, connection_record):
    """Enforce foreign keys for every SQLite connection."""
    if settings.resolved_database_url.startswith("sqlite"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI dependency for yielding a database session."""
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _migrate_columns(target_engine=engine):
    """Existing non-destructive migrations for audio and research tables."""
    try:
        inspector = inspect(target_engine)
        if "audio_assets" in inspector.get_table_names():
            existing_audio_cols = {c["name"] for c in inspector.get_columns("audio_assets")}
            if "mime_type" not in existing_audio_cols:
                with target_engine.begin() as conn:
                    conn.execute(text("ALTER TABLE audio_assets ADD COLUMN mime_type VARCHAR(50)"))
                logger.info("Migrated audio_assets: added column 'mime_type'")

        if "research_topics" in inspector.get_table_names():
            existing_cols = {c["name"] for c in inspector.get_columns("research_topics")}
            new_cols = [
                ("category_id", "VARCHAR(50) DEFAULT 'breaking_news'"),
                ("primary_entity", "VARCHAR(150)"),
                ("entities", "JSON DEFAULT '[]'"),
                ("content_hash", "VARCHAR(64)"),
                ("publication_date", "DATETIME"),
                ("score_breakdown", "JSON DEFAULT '{}'"),
                ("is_rumour", "INTEGER DEFAULT 0"),
                ("verification_status", "VARCHAR(50) DEFAULT 'unverified'"),
                ("claim_evidence", "JSON DEFAULT '[]'"),
                ("video_angles", "JSON DEFAULT '[]'"),
                ("policy_flags", "JSON DEFAULT '[]'"),
                ("approval_status", "VARCHAR(50) DEFAULT 'pending'"),
                ("approval_notes", "TEXT"),
            ]

            with target_engine.begin() as conn:
                for col_name, col_def in new_cols:
                    if col_name not in existing_cols:
                        conn.execute(text(f"ALTER TABLE research_topics ADD COLUMN {col_name} {col_def}"))
                        logger.info("Migrated research_topics: added column '%s'", col_name)
    except Exception as exc:
        logger.warning("Column migration notice (non-fatal): %s", exc)


def _migrate_publishing_columns(target_engine=engine):
    """
    Add additive PublishingJob and PlatformPublication queue fields.

    This migration never drops or rewrites existing rows. Existing SQLite tables
    receive only new nullable/defaulted columns. The SQLAlchemy metadata constraints
    apply to newly created tables and future application writes; existing SQLite
    table constraints are documented as a known limitation until an Alembic table
    rebuild migration is introduced.
    """
    try:
        inspector = inspect(target_engine)
        table_names = set(inspector.get_table_names())

        publishing_job_columns = [
            ("attempt_count", "INTEGER NOT NULL DEFAULT 0"),
            ("max_attempts", "INTEGER NOT NULL DEFAULT 3"),
            ("next_attempt_at", "DATETIME"),
            ("last_attempt_at", "DATETIME"),
            ("worker_id", "VARCHAR(255)"),
            ("lease_expires_at", "DATETIME"),
            ("safe_error_summary", "TEXT"),
        ]
        platform_publication_columns = [
            ("attempt_count", "INTEGER NOT NULL DEFAULT 0"),
            ("max_attempts", "INTEGER NOT NULL DEFAULT 3"),
            ("next_attempt_at", "DATETIME"),
            ("last_attempt_at", "DATETIME"),
            ("safe_error_summary", "TEXT"),
        ]

        if "publishing_jobs" in table_names:
            existing_columns = {c["name"] for c in inspector.get_columns("publishing_jobs")}
            with target_engine.begin() as conn:
                for column_name, column_definition in publishing_job_columns:
                    if column_name not in existing_columns:
                        conn.execute(text(
                            f"ALTER TABLE publishing_jobs ADD COLUMN {column_name} {column_definition}"
                        ))
                        logger.info("Migrated publishing_jobs: added column '%s'", column_name)

        if "platform_publications" in table_names:
            existing_columns = {c["name"] for c in inspector.get_columns("platform_publications")}
            with target_engine.begin() as conn:
                for column_name, column_definition in platform_publication_columns:
                    if column_name not in existing_columns:
                        conn.execute(text(
                            f"ALTER TABLE platform_publications ADD COLUMN {column_name} {column_definition}"
                        ))
                        logger.info("Migrated platform_publications: added column '%s'", column_name)

        # create_all() does not add indexes to existing tables. These statements
        # are idempotent and cover claim/retry/recovery lookups for existing DBs.
        with target_engine.begin() as conn:
            conn.execute(text(
                "CREATE INDEX IF NOT EXISTS ix_publishing_jobs_claim "
                "ON publishing_jobs(execution_status, next_attempt_at, lease_expires_at)"
            ))
            conn.execute(text(
                "CREATE INDEX IF NOT EXISTS ix_publishing_jobs_worker_id "
                "ON publishing_jobs(worker_id)"
            ))
            conn.execute(text(
                "CREATE INDEX IF NOT EXISTS ix_publishing_jobs_lease_expires_at "
                "ON publishing_jobs(lease_expires_at)"
            ))
            conn.execute(text(
                "CREATE INDEX IF NOT EXISTS ix_platform_publications_retry "
                "ON platform_publications(publication_status, next_attempt_at)"
            ))
            conn.execute(text(
                "CREATE INDEX IF NOT EXISTS ix_platform_publications_next_attempt_at "
                "ON platform_publications(next_attempt_at)"
            ))
    except Exception as exc:
        logger.error("Publishing schema migration failed: %s", exc, exc_info=True)
        raise


def init_db():
    """Initialize all SQLAlchemy tables and apply additive migrations."""
    try:
        from backend.models import (
            base,
            content,
            system,
            policy,
            research,
            script,
            audio,
            video,
            monetization,
            publishing,
        )
        Base.metadata.create_all(bind=engine)
        _migrate_columns(engine)
        _migrate_publishing_columns(engine)
        logger.info("Database tables initialized successfully on %s", settings.resolved_database_url)
        return True
    except Exception as exc:
        logger.error("Failed to initialize database tables: %s", exc, exc_info=True)
        raise


def check_db_connection() -> dict:
    """Verifies that SQLite engine can connect and execute SQL."""
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1")).scalar()
            return {
                "status": "connected" if result == 1 else "unhealthy",
                "database": "SQLite",
                "url": settings.resolved_database_url,
            }
    except Exception as exc:
        return {
            "status": "disconnected",
            "error": str(exc),
            "database": "SQLite",
        }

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
    """Enforce SQLite foreign keys on every application connection."""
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


def _table_sql(target_engine, table_name: str):
    with target_engine.connect() as conn:
        row = conn.execute(
            text("SELECT sql FROM sqlite_master WHERE type='table' AND name=:name"),
            {"name": table_name},
        ).first()
    return (row[0] if row and row[0] else "").lower()


def _publishing_job_table_needs_rebuild(target_engine) -> bool:
    inspector = inspect(target_engine)
    if "publishing_jobs" not in inspector.get_table_names():
        return False

    columns = {c["name"] for c in inspector.get_columns("publishing_jobs")}
    required_columns = {
        "attempt_count", "max_attempts", "next_attempt_at", "last_attempt_at",
        "worker_id", "lease_expires_at", "safe_error_summary",
    }
    if not required_columns.issubset(columns):
        return True

    sql = _table_sql(target_engine, "publishing_jobs")
    required_tokens = (
        "ck_publishing_jobs_attempt_count_nonnegative",
        "ck_publishing_jobs_max_attempts_positive",
        "ck_publishing_jobs_attempt_within_limit",
        "ck_publishing_jobs_execution_status",
        "ck_publishing_jobs_lease_consistency",
        "default 0",
        "default 3",
    )
    return any(token not in sql for token in required_tokens)


def _platform_publication_table_needs_rebuild(target_engine) -> bool:
    inspector = inspect(target_engine)
    if "platform_publications" not in inspector.get_table_names():
        return False

    columns = {c["name"] for c in inspector.get_columns("platform_publications")}
    required_columns = {
        "attempt_count", "max_attempts", "next_attempt_at",
        "last_attempt_at", "safe_error_summary",
    }
    if not required_columns.issubset(columns):
        return True

    sql = _table_sql(target_engine, "platform_publications")
    required_tokens = (
        "ck_platform_publications_attempt_count_nonnegative",
        "ck_platform_publications_max_attempts_positive",
        "ck_platform_publications_attempt_within_limit",
        "ck_platform_publications_status",
        "default 0",
        "default 3",
    )
    return any(token not in sql for token in required_tokens)


def _column_expression(columns, name: str, fallback: str) -> str:
    return f'"{name}"' if name in columns else fallback


def _rebuild_publishing_jobs(target_engine) -> None:
    inspector = inspect(target_engine)
    columns = {c["name"] for c in inspector.get_columns("publishing_jobs")}

    id_expr = _column_expression(columns, "id", "NULL")
    video_project_expr = _column_expression(columns, "video_project_id", "NULL")
    requested_by_expr = _column_expression(columns, "requested_by", "'legacy-editor'")
    status_expr = _column_expression(columns, "execution_status", "'queued'")
    scheduled_expr = _column_expression(columns, "scheduled_at", "NULL")
    started_expr = _column_expression(columns, "started_at", "NULL")
    completed_expr = _column_expression(columns, "completed_at", "NULL")
    error_expr = _column_expression(columns, "error_message", "NULL")
    safe_error_expr = _column_expression(columns, "safe_error_summary", "NULL")
    last_attempt_expr = _column_expression(columns, "last_attempt_at", "NULL")
    next_attempt_expr = _column_expression(columns, "next_attempt_at", "NULL")
    worker_expr = _column_expression(columns, "worker_id", "NULL")
    lease_expr = _column_expression(columns, "lease_expires_at", "NULL")
    idempotency_expr = _column_expression(columns, "idempotency_key", "'legacy-' || CAST(id AS TEXT)")
    created_expr = _column_expression(columns, "created_at", "CURRENT_TIMESTAMP")
    updated_expr = _column_expression(columns, "updated_at", "CURRENT_TIMESTAMP")

    max_expr = (
        "CASE WHEN " + _column_expression(columns, "max_attempts", "NULL")
        + " IS NULL OR CAST(" + _column_expression(columns, "max_attempts", "NULL")
        + " AS INTEGER) < 1 THEN 3 ELSE CAST(" + _column_expression(columns, "max_attempts", "NULL")
        + " AS INTEGER) END"
    )
    attempt_expr = (
        "CASE WHEN " + _column_expression(columns, "attempt_count", "NULL")
        + " IS NULL OR CAST(" + _column_expression(columns, "attempt_count", "NULL")
        + " AS INTEGER) < 0 THEN 0 ELSE CASE WHEN CAST(" + _column_expression(columns, "attempt_count", "NULL")
        + " AS INTEGER) > (" + max_expr + ") THEN (" + max_expr
        + ") ELSE CAST(" + _column_expression(columns, "attempt_count", "NULL")
        + " AS INTEGER) END END"
    )

    if not target_engine.url.database or not str(target_engine.url).startswith("sqlite"):
        return

    with target_engine.connect() as conn:
        conn.exec_driver_sql("PRAGMA foreign_keys=OFF")
        trans = conn.begin()
        try:
            conn.exec_driver_sql("DROP TABLE IF EXISTS publishing_jobs_stage3a")
            conn.exec_driver_sql("""
                CREATE TABLE publishing_jobs_stage3a (
                    id INTEGER NOT NULL PRIMARY KEY,
                    video_project_id INTEGER NOT NULL,
                    requested_by VARCHAR(255) NOT NULL,
                    execution_status VARCHAR(50) NOT NULL DEFAULT 'queued',
                    scheduled_at DATETIME,
                    started_at DATETIME,
                    completed_at DATETIME,
                    error_message TEXT,
                    safe_error_summary TEXT,
                    attempt_count INTEGER NOT NULL DEFAULT 0,
                    max_attempts INTEGER NOT NULL DEFAULT 3,
                    next_attempt_at DATETIME,
                    last_attempt_at DATETIME,
                    worker_id VARCHAR(255),
                    lease_expires_at DATETIME,
                    idempotency_key VARCHAR(128) NOT NULL,
                    created_at DATETIME NOT NULL,
                    updated_at DATETIME NOT NULL,
                    FOREIGN KEY(video_project_id) REFERENCES video_projects(id),
                    CONSTRAINT uq_publishing_jobs_idempotency_key UNIQUE(idempotency_key),
                    CONSTRAINT ck_publishing_jobs_attempt_count_nonnegative CHECK (attempt_count >= 0),
                    CONSTRAINT ck_publishing_jobs_max_attempts_positive CHECK (max_attempts >= 1),
                    CONSTRAINT ck_publishing_jobs_attempt_within_limit CHECK (attempt_count <= max_attempts),
                    CONSTRAINT ck_publishing_jobs_execution_status CHECK (execution_status IN ('draft', 'queued', 'running', 'completed', 'failed', 'cancelled')),
                    CONSTRAINT ck_publishing_jobs_lease_consistency CHECK ((worker_id IS NULL AND lease_expires_at IS NULL) OR (worker_id IS NOT NULL AND lease_expires_at IS NOT NULL))
                )
            """)
            conn.execute(text(
                f"""
                INSERT INTO publishing_jobs_stage3a (
                    id, video_project_id, requested_by, execution_status,
                    scheduled_at, started_at, completed_at, error_message,
                    safe_error_summary, attempt_count, max_attempts,
                    next_attempt_at, last_attempt_at, worker_id, lease_expires_at,
                    idempotency_key, created_at, updated_at
                )
                SELECT
                    {id_expr}, {video_project_expr}, {requested_by_expr}, {status_expr},
                    {scheduled_expr}, {started_expr}, {completed_expr}, {error_expr},
                    {safe_error_expr}, {attempt_expr}, {max_expr},
                    {next_attempt_expr}, {last_attempt_expr},
                    CASE WHEN {worker_expr} IS NOT NULL AND {lease_expr} IS NOT NULL THEN {worker_expr} ELSE NULL END,
                    CASE WHEN {worker_expr} IS NOT NULL AND {lease_expr} IS NOT NULL THEN {lease_expr} ELSE NULL END,
                    {idempotency_expr}, {created_expr}, {updated_expr}
                FROM publishing_jobs
                """
            ))
            conn.exec_driver_sql("DROP TABLE publishing_jobs")
            conn.exec_driver_sql("ALTER TABLE publishing_jobs_stage3a RENAME TO publishing_jobs")
            trans.commit()
        except Exception:
            trans.rollback()
            raise
        finally:
            conn.exec_driver_sql("PRAGMA foreign_keys=ON")


def _rebuild_platform_publications(target_engine) -> None:
    inspector = inspect(target_engine)
    columns = {c["name"] for c in inspector.get_columns("platform_publications")}

    max_expr = (
        "CASE WHEN " + _column_expression(columns, "max_attempts", "NULL")
        + " IS NULL OR CAST(" + _column_expression(columns, "max_attempts", "NULL")
        + " AS INTEGER) < 1 THEN 3 ELSE CAST(" + _column_expression(columns, "max_attempts", "NULL")
        + " AS INTEGER) END"
    )
    attempt_expr = (
        "CASE WHEN " + _column_expression(columns, "attempt_count", "NULL")
        + " IS NULL OR CAST(" + _column_expression(columns, "attempt_count", "NULL")
        + " AS INTEGER) < 0 THEN 0 ELSE CASE WHEN CAST(" + _column_expression(columns, "attempt_count", "NULL")
        + " AS INTEGER) > (" + max_expr + ") THEN (" + max_expr
        + ") ELSE CAST(" + _column_expression(columns, "attempt_count", "NULL")
        + " AS INTEGER) END END"
    )

    expressions = {
        "id": _column_expression(columns, "id", "NULL"),
        "job": _column_expression(columns, "publishing_job_id", "NULL"),
        "account": _column_expression(columns, "social_account_id", "NULL"),
        "platform": _column_expression(columns, "platform", "'unknown'"),
        "post_id": _column_expression(columns, "platform_post_id", "NULL"),
        "url": _column_expression(columns, "published_url", "NULL"),
        "status": _column_expression(columns, "publication_status", "'pending'"),
        "error_code": _column_expression(columns, "platform_error_code", "NULL"),
        "error_message": _column_expression(columns, "platform_error_message", "NULL"),
        "next_attempt": _column_expression(columns, "next_attempt_at", "NULL"),
        "last_attempt": _column_expression(columns, "last_attempt_at", "NULL"),
        "safe_error": _column_expression(columns, "safe_error_summary", "NULL"),
        "created": _column_expression(columns, "created_at", "CURRENT_TIMESTAMP"),
        "updated": _column_expression(columns, "updated_at", "CURRENT_TIMESTAMP"),
    }

    if not target_engine.url.database or not str(target_engine.url).startswith("sqlite"):
        return

    with target_engine.connect() as conn:
        conn.exec_driver_sql("PRAGMA foreign_keys=OFF")
        trans = conn.begin()
        try:
            conn.exec_driver_sql("DROP TABLE IF EXISTS platform_publications_stage3a")
            conn.exec_driver_sql("""
                CREATE TABLE platform_publications_stage3a (
                    id INTEGER NOT NULL PRIMARY KEY,
                    publishing_job_id INTEGER NOT NULL,
                    social_account_id INTEGER,
                    platform VARCHAR(50) NOT NULL,
                    platform_post_id VARCHAR(255),
                    published_url VARCHAR(1000),
                    publication_status VARCHAR(50) NOT NULL DEFAULT 'pending',
                    platform_error_code VARCHAR(100),
                    platform_error_message TEXT,
                    attempt_count INTEGER NOT NULL DEFAULT 0,
                    max_attempts INTEGER NOT NULL DEFAULT 3,
                    next_attempt_at DATETIME,
                    last_attempt_at DATETIME,
                    safe_error_summary TEXT,
                    created_at DATETIME NOT NULL,
                    updated_at DATETIME NOT NULL,
                    FOREIGN KEY(publishing_job_id) REFERENCES publishing_jobs(id),
                    FOREIGN KEY(social_account_id) REFERENCES social_accounts(id) ON DELETE SET NULL,
                    CONSTRAINT ck_platform_publications_attempt_count_nonnegative CHECK (attempt_count >= 0),
                    CONSTRAINT ck_platform_publications_max_attempts_positive CHECK (max_attempts >= 1),
                    CONSTRAINT ck_platform_publications_attempt_within_limit CHECK (attempt_count <= max_attempts),
                    CONSTRAINT ck_platform_publications_status CHECK (publication_status IN ('pending', 'uploading', 'processing', 'published', 'failed'))
                )
            """)
            conn.execute(text(
                f"""
                INSERT INTO platform_publications_stage3a (
                    id, publishing_job_id, social_account_id, platform,
                    platform_post_id, published_url, publication_status,
                    platform_error_code, platform_error_message,
                    attempt_count, max_attempts, next_attempt_at, last_attempt_at,
                    safe_error_summary, created_at, updated_at
                )
                SELECT
                    {expressions['id']}, {expressions['job']}, {expressions['account']}, {expressions['platform']},
                    {expressions['post_id']}, {expressions['url']}, {expressions['status']},
                    {expressions['error_code']}, {expressions['error_message']},
                    {attempt_expr}, {max_expr}, {expressions['next_attempt']}, {expressions['last_attempt']},
                    {expressions['safe_error']}, {expressions['created']}, {expressions['updated']}
                FROM platform_publications
                """
            ))
            conn.exec_driver_sql("DROP TABLE platform_publications")
            conn.exec_driver_sql("ALTER TABLE platform_publications_stage3a RENAME TO platform_publications")
            trans.commit()
        except Exception:
            trans.rollback()
            raise
        finally:
            conn.exec_driver_sql("PRAGMA foreign_keys=ON")


def _ensure_publishing_indexes(target_engine) -> None:
    inspector = inspect(target_engine)
    table_names = set(inspector.get_table_names())

    with target_engine.begin() as conn:
        if "publishing_jobs" in table_names:
            for index_name in (
                "ix_publishing_jobs_claim",
                "ix_publishing_jobs_lease_expires_at",
            ):
                conn.execute(text(f"DROP INDEX IF EXISTS {index_name}"))
            conn.execute(text(
                "CREATE UNIQUE INDEX IF NOT EXISTS ix_publishing_jobs_idempotency_key "
                "ON publishing_jobs(idempotency_key)"
            ))
            conn.execute(text(
                "CREATE INDEX IF NOT EXISTS ix_publishing_jobs_video_project_id "
                "ON publishing_jobs(video_project_id)"
            ))
            conn.execute(text(
                "CREATE INDEX IF NOT EXISTS ix_publishing_jobs_execution_status "
                "ON publishing_jobs(execution_status)"
            ))
            conn.execute(text(
                "CREATE INDEX IF NOT EXISTS ix_publishing_jobs_worker_id "
                "ON publishing_jobs(worker_id)"
            ))
            conn.execute(text(
                "CREATE INDEX IF NOT EXISTS ix_publishing_jobs_scheduled_queue "
                "ON publishing_jobs(execution_status, scheduled_at, next_attempt_at, lease_expires_at)"
            ))
        if "platform_publications" in table_names:
            conn.execute(text("DROP INDEX IF EXISTS ix_platform_publications_next_attempt_at"))
            conn.execute(text(
                "CREATE INDEX IF NOT EXISTS ix_platform_publications_retry "
                "ON platform_publications(publication_status, next_attempt_at)"
            ))


def _migrate_publishing_columns(target_engine=engine):
    """Rebuild legacy SQLite publishing tables when constraints are incomplete, or migrate additively."""
    if not str(target_engine.url).startswith("sqlite"):
        return

    try:
        inspector = inspect(target_engine)
        table_names = set(inspector.get_table_names())

        if "publishing_jobs" in table_names:
            if _publishing_job_table_needs_rebuild(target_engine):
                _rebuild_publishing_jobs(target_engine)

        if "platform_publications" in table_names:
            if _platform_publication_table_needs_rebuild(target_engine):
                _rebuild_platform_publications(target_engine)

        _ensure_publishing_indexes(target_engine)

        inspector = inspect(target_engine)
        table_names = set(inspector.get_table_names())

        # Add columns defensively for databases that contain neither constraint nor
        # rebuilt table shape, after create_all has run or for direct migration calls.
        if "publishing_jobs" in table_names:
            existing_columns = {c["name"] for c in inspector.get_columns("publishing_jobs")}
            new_columns = [
                ("attempt_count", "INTEGER NOT NULL DEFAULT 0"),
                ("max_attempts", "INTEGER NOT NULL DEFAULT 3"),
                ("next_attempt_at", "DATETIME"),
                ("last_attempt_at", "DATETIME"),
                ("worker_id", "VARCHAR(255)"),
                ("lease_expires_at", "DATETIME"),
                ("safe_error_summary", "TEXT"),
            ]
            with target_engine.begin() as conn:
                for name, definition in new_columns:
                    if name not in existing_columns:
                        conn.execute(text(f"ALTER TABLE publishing_jobs ADD COLUMN {name} {definition}"))

        if "platform_publications" in table_names:
            existing_columns = {c["name"] for c in inspector.get_columns("platform_publications")}
            new_columns = [
                ("attempt_count", "INTEGER NOT NULL DEFAULT 0"),
                ("max_attempts", "INTEGER NOT NULL DEFAULT 3"),
                ("next_attempt_at", "DATETIME"),
                ("last_attempt_at", "DATETIME"),
                ("safe_error_summary", "TEXT"),
            ]
            with target_engine.begin() as conn:
                for name, definition in new_columns:
                    if name not in existing_columns:
                        conn.execute(text(f"ALTER TABLE platform_publications ADD COLUMN {name} {definition}"))

        _ensure_publishing_indexes(target_engine)
    except Exception as exc:
        logger.error("Publishing schema migration failed: %s", exc, exc_info=True)
        raise


def init_db():
    """Initialize all SQLAlchemy tables and apply additive/rebuilt migrations."""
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

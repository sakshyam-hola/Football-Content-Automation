"""
FootyFlow AI - Database Engine and Session Management
SQLite with SQLAlchemy 2.0 connection lifecycle and automatic schema migrations.
"""
import logging
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from backend.config import settings

logger = logging.getLogger("FootyFlow.Database")

# SQLite connection args for concurrent single-process access
connect_args = {"check_same_thread": False} if settings.resolved_database_url.startswith("sqlite") else {}

engine = create_engine(
    settings.resolved_database_url,
    connect_args=connect_args,
    echo=False,
    pool_pre_ping=True
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI dependency for yielding database session."""
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _migrate_columns():
    """Dynamically ensures newly added columns exist in SQLite tables."""
    try:
        inspector = inspect(engine)
        if "audio_assets" in inspector.get_table_names():
            existing_audio_cols = {c["name"] for c in inspector.get_columns("audio_assets")}
            if "mime_type" not in existing_audio_cols:
                with engine.connect() as conn:
                    conn.execute(text("ALTER TABLE audio_assets ADD COLUMN mime_type VARCHAR(50)"))
                    conn.commit()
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
            
            with engine.connect() as conn:
                for col_name, col_def in new_cols:
                    if col_name not in existing_cols:
                        conn.execute(text(f"ALTER TABLE research_topics ADD COLUMN {col_name} {col_def}"))
                        logger.info("Migrated research_topics: added column '%s'", col_name)
                conn.commit()
    except Exception as exc:
        logger.warning("Column migration notice (non-fatal): %s", exc)


def init_db():
    """Initializes database schema and ensures all tables and columns exist."""
    try:
        from backend.models import base, content, system, policy, research, script, audio, video, monetization
        Base.metadata.create_all(bind=engine)
        _migrate_columns()
        logger.info("Database tables initialized successfully on %s", settings.resolved_database_url)
        return True
    except Exception as exc:
        logger.error("Failed to initialize database tables: %s", exc, exc_info=True)
        raise exc


def check_db_connection() -> dict:
    """Verifies that SQLite engine can connect and execute queries."""
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1")).scalar()
            return {
                "status": "connected" if result == 1 else "unhealthy",
                "database": "SQLite",
                "url": settings.resolved_database_url
            }
    except Exception as exc:
        return {
            "status": "disconnected",
            "error": str(exc),
            "database": "SQLite"
        }

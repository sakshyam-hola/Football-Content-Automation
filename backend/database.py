"""
FootyFlow AI - Database Engine and Session Management
SQLite with SQLAlchemy 2.0 connection lifecycle.
"""
import logging
from sqlalchemy import create_engine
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


def init_db():
    """Initializes database schema and ensures all tables exist."""
    try:
        from backend.models import base, content, system
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables initialized successfully on %s", settings.resolved_database_url)
        return True
    except Exception as exc:
        logger.error("Failed to initialize database tables: %s", exc, exc_info=True)
        raise exc


def check_db_connection() -> dict:
    """Verifies that SQLite engine can connect and execute queries."""
    try:
        from sqlalchemy import text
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

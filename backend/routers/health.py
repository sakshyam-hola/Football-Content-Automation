"""
Health and System Status Router.
"""
import sys
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.config import settings, BASE_DIR
from backend.database import get_db, check_db_connection
from backend.services.ollama_service import ollama_service
from backend.services.ffmpeg_service import ffmpeg_service
from backend.schemas.health import HealthResponse, SystemInfoResponse

router = APIRouter(prefix="/api/v1", tags=["Health & System"])


@router.get("/health", response_model=HealthResponse)
async def get_health_status():
    """
    Core API health endpoint checking DB, Ollama, and FFmpeg subsystems.
    """
    db_status = check_db_connection()
    ollama_status = await ollama_service.check_status()
    ffmpeg_status = ffmpeg_service.check_status()

    overall_status = "healthy" if db_status.get("status") == "connected" else "degraded"

    return HealthResponse(
        status=overall_status,
        app_name=settings.APP_NAME,
        version="0.1.0",
        environment=settings.APP_ENV,
        timestamp=datetime.now(timezone.utc),
        database=db_status,
        services={
            "ollama": ollama_status,
            "ffmpeg": ffmpeg_status
        }
    )


@router.get("/system/info", response_model=SystemInfoResponse)
async def get_system_info():
    """Returns technical runtime details."""
    ffmpeg_info = ffmpeg_service.check_status()
    return SystemInfoResponse(
        app_name=settings.APP_NAME,
        version="0.1.0",
        python_version=sys.version.split()[0],
        base_directory=str(BASE_DIR),
        database_url=settings.DATABASE_URL,
        ollama_endpoint=settings.OLLAMA_BASE_URL,
        ffmpeg_available=ffmpeg_info.get("available", False)
    )

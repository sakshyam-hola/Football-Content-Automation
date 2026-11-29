"""
Settings & Configuration Router.
"""
from typing import Dict, Any
from fastapi import APIRouter
from backend.config import settings

router = APIRouter(prefix="/api/v1/settings", tags=["Settings"])


@router.get("", response_model=Dict[str, Any])
async def get_settings():
    """Returns safe runtime settings."""
    return {
        "app_name": settings.APP_NAME,
        "app_env": settings.APP_ENV,
        "debug": settings.DEBUG,
        "api_port": settings.API_PORT,
        "dashboard_port": settings.DASHBOARD_PORT,
        "database_url": settings.DATABASE_URL,
        "ollama_base_url": settings.OLLAMA_BASE_URL,
        "ollama_model": settings.OLLAMA_MODEL,
        "ffmpeg_binary_path": settings.FFMPEG_BINARY_PATH,
        "temp_media_dir": settings.TEMP_MEDIA_DIR,
        "output_media_dir": settings.OUTPUT_MEDIA_DIR,
    }

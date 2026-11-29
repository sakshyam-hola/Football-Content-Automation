"""
Routers module exports.
"""
from backend.routers.health import router as health_router
from backend.routers.agents import router as agents_router
from backend.routers.content import router as content_router
from backend.routers.settings import router as settings_router
from backend.routers.policy import router as policy_router
from backend.routers.research import router as research_router
from backend.routers.scripts import router as scripts_router
from backend.routers.voice import router as voice_router
from backend.routers.video import router as video_router
from backend.routers.monetization import router as monetization_router

__all__ = [
    "health_router",
    "agents_router",
    "content_router",
    "settings_router",
    "policy_router",
    "research_router",
    "scripts_router",
    "voice_router",
    "video_router",
    "monetization_router",
]

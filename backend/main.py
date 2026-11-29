"""
FootyFlow AI - FastAPI Main Application
"""
import traceback
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.config import settings
from backend.logging_config import logger
from backend.database import init_db, SessionLocal
from backend.services.policy_service import policy_service
from backend.services.research_service import research_service
from backend.services.monetization_recovery import recover_interrupted_assessments
from backend.services.monetization_queue import monetization_worker_queue
from backend.routers import (
    health_router,
    agents_router,
    content_router,
    settings_router,
    policy_router,
    research_router,
    scripts_router,
    voice_router,
    video_router,
    monetization_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle management."""
    logger.info("Starting up %s (env: %s)...", settings.APP_NAME, settings.APP_ENV)
    try:
        init_db()
        logger.info("Database initialized successfully.")
        
        # Seed official policy sources and research registry on startup
        db = SessionLocal()
        try:
            policy_service.seed_official_sources(db)
            research_service.seed_defaults(db)
            recover_interrupted_assessments(db)
        finally:
            db.close()
    except Exception as exc:
        logger.error("Database initialization error on startup: %s", exc)
    
    yield
    
    logger.info("Shutting down %s...", settings.APP_NAME)
    monetization_worker_queue.shutdown(wait=False)


app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered automation platform for football short-form video creation (Shorts, Reels, TikTok).",
    version="0.6.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS Middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global unhandled exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error("Unhandled error processing %s: %s", request.url.path, exc, exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "message": str(exc),
            "path": request.url.path,
            "details": traceback.format_exc() if settings.DEBUG else None
        }
    )

# Include Routers
app.include_router(health_router)
app.include_router(agents_router)
app.include_router(content_router)
app.include_router(settings_router)
app.include_router(policy_router)
app.include_router(research_router)
app.include_router(scripts_router)
app.include_router(voice_router)
app.include_router(video_router)
app.include_router(monetization_router)


@app.get("/", tags=["Root"])
async def root():
    """Root entrypoint displaying service status and docs URL."""
    return JSONResponse({
        "message": f"Welcome to {settings.APP_NAME} API",
        "status": "online",
        "documentation": "/docs",
        "health_check": "/api/v1/health",
        "policy_status": "/api/v1/policy/status",
        "research_topics": "/api/v1/research/topics",
        "scripts": "/api/v1/scripts",
        "voice": "/api/v1/voice/assets",
        "video": "/api/v1/video/projects",
        "monetization": "/api/v1/monetization/assessments"
    })

"""
Pydantic schemas for Health & System Status.
"""
from datetime import datetime
from typing import Dict, Any, List
from pydantic import BaseModel, Field


class ServiceStatus(BaseModel):
    name: str
    status: str
    details: Dict[str, Any] = Field(default_factory=dict)


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    environment: str
    timestamp: datetime
    database: Dict[str, Any]
    services: Dict[str, Any]


class SystemInfoResponse(BaseModel):
    app_name: str
    version: str
    python_version: str
    base_directory: str
    database_url: str
    ollama_endpoint: str
    ffmpeg_available: bool

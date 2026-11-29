"""
Tests for FastAPI Health, SQLite Database Connection, and System Diagnostics.
"""
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import check_db_connection

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "FootyFlow AI" in data["message"]
    assert data["status"] == "online"


def test_sqlite_direct_connection():
    db_check = check_db_connection()
    assert db_check["status"] == "connected"
    assert db_check["database"] == "SQLite"


def test_health_endpoint():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ["healthy", "degraded"]
    assert data["app_name"] == "FootyFlow AI"
    assert data["database"]["status"] == "connected"
    assert "services" in data
    assert "ollama" in data["services"]
    assert "ffmpeg" in data["services"]


def test_system_info_endpoint():
    response = client.get("/api/v1/system/info")
    assert response.status_code == 200
    data = response.json()
    assert data["app_name"] == "FootyFlow AI"
    assert "python_version" in data
    assert "database_url" in data

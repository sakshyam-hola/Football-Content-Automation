"""
Convenience launcher for the FootyFlow AI FastAPI backend server.
Runs reliably from any working directory on Windows 11.
"""
import sys
from pathlib import Path
import uvicorn

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import settings

if __name__ == "__main__":
    print(f"============================================================")
    print(f"Starting {settings.APP_NAME} Backend")
    print(f"URL: http://{settings.API_HOST}:{settings.API_PORT}")
    print(f"Docs: http://{settings.API_HOST}:{settings.API_PORT}/docs")
    print(f"Health: http://{settings.API_HOST}:{settings.API_PORT}/api/v1/health")
    print(f"============================================================")
    uvicorn.run(
        "backend.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG,
        app_dir=str(PROJECT_ROOT),
        log_level="info"
    )

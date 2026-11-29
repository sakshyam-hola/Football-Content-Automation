"""
Convenience launcher for the FootyFlow AI Streamlit dashboard.
Runs reliably from any working directory on Windows 11.
"""
import sys
import subprocess
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import settings

if __name__ == "__main__":
    app_path = (PROJECT_ROOT / "dashboard" / "app.py").resolve()
    print(f"============================================================")
    print(f"Starting {settings.APP_NAME} Dashboard")
    print(f"URL: http://localhost:{settings.DASHBOARD_PORT}")
    print(f"============================================================")
    cmd = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(app_path),
        f"--server.port={settings.DASHBOARD_PORT}",
        "--server.headless=false"
    ]
    subprocess.run(cmd, cwd=str(PROJECT_ROOT))

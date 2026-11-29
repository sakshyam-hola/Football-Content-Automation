"""
FootyFlow AI - Configuration Management
Loads settings from .env file or environment variables.
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Base Directory: root of the project
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # Application Info
    APP_NAME: str = "FootyFlow AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_HOST: str = "127.0.0.1"
    API_PORT: int = 8000
    DASHBOARD_PORT: int = 8501

    # Database
    DATABASE_URL: str = "sqlite:///./data/footyflow.db"

    # AI / LLM Integration (Ollama)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2:latest"
    OLLAMA_TIMEOUT_SECONDS: int = 60

    # Video & Media Processing
    FFMPEG_BINARY_PATH: str = "ffmpeg"
    TEMP_MEDIA_DIR: str = "./temp"
    OUTPUT_MEDIA_DIR: str = "./output"

    # Future integration keys (optional placeholders)
    OPENAI_API_KEY: str | None = None
    ELEVENLABS_API_KEY: str | None = None
    N8N_WEBHOOK_URL: str | None = None

    # Monetization Guardian Background Worker Queue (Phase 7)
    MONETIZATION_ASYNC_WORKERS: int = 2
    MONETIZATION_MAX_QUEUE_SIZE: int = 10

    # Publishing Agent & Distribution (Phase 8)
    PUBLISHING_TOKEN_ENCRYPTION_KEY: str | None = None
    PUBLISHING_MOCK_MODE: bool = True
    PUBLISHING_ASYNC_WORKERS: int = 2
    PUBLISHING_MAX_QUEUE_SIZE: int = 10

    model_config = SettingsConfigDict(
        env_file=os.path.join(BASE_DIR, ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def resolved_database_url(self) -> str:
        """
        Resolves relative SQLite URLs to absolute paths anchored to BASE_DIR.
        Prevents split database files when executing from subdirectories.
        """
        if self.DATABASE_URL.startswith("sqlite:///./"):
            relative_part = self.DATABASE_URL[len("sqlite:///./"):]
            absolute_db_path = (BASE_DIR / relative_part).resolve()
            return f"sqlite:///{absolute_db_path.as_posix()}"
        return self.DATABASE_URL

    def resolve_paths(self):
        """Ensure local data, temp, and output directories exist."""
        data_dir = BASE_DIR / "data"
        temp_dir = BASE_DIR / "temp"
        output_dir = BASE_DIR / "output"
        
        for directory in [data_dir, temp_dir, output_dir]:
            directory.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.resolve_paths()

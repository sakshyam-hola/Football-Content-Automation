"""
Ollama Local AI Provider Service.
Provides status verification and model inspection.
"""
import logging
import httpx
from typing import Dict, Any, List
from backend.config import settings

logger = logging.getLogger("FootyFlow.Ollama")


class OllamaService:
    def __init__(self, base_url: str = settings.OLLAMA_BASE_URL):
        self.base_url = base_url.rstrip("/")

    async def check_status(self) -> Dict[str, Any]:
        """Checks if the local Ollama instance is accessible."""
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                if response.status_code == 200:
                    data = response.json()
                    models = [m.get("name") for m in data.get("models", [])]
                    return {
                        "status": "online",
                        "available": True,
                        "base_url": self.base_url,
                        "configured_model": settings.OLLAMA_MODEL,
                        "installed_models": models,
                        "model_ready": settings.OLLAMA_MODEL in models
                    }
                return {
                    "status": "unexpected_status",
                    "available": False,
                    "code": response.status_code,
                    "base_url": self.base_url
                }
        except httpx.ConnectError:
            return {
                "status": "offline",
                "available": False,
                "message": f"Could not connect to Ollama at {self.base_url}. Start Ollama service locally.",
                "base_url": self.base_url
            }
        except Exception as exc:
            return {
                "status": "error",
                "available": False,
                "error": str(exc),
                "base_url": self.base_url
            }


ollama_service = OllamaService()

"""
FootyFlow AI - Logging Configuration
Provides unified, formatted logging across API, Agents, and Background tasks.
"""
import sys
import logging
from pathlib import Path
from backend.config import settings, BASE_DIR

LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIR / "footyflow.log"

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | [%(name)s] %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logging():
    log_level = logging.DEBUG if settings.DEBUG else logging.INFO

    # Root logger configuration
    logging.basicConfig(
        level=log_level,
        format=LOG_FORMAT,
        datefmt=DATE_FORMAT,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(LOG_FILE, encoding="utf-8")
        ]
    )

    # Suppress verbose noise from third-party libraries
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("watchfiles").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)

    logger = logging.getLogger("FootyFlow")
    logger.info("FootyFlow AI logger initialized. Level: %s", logging.getLevelName(log_level))
    return logger


logger = setup_logging()

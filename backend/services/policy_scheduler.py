"""
FootyFlow AI - Policy Scheduler Service
Coordinates scheduled periodic crawls with concurrency locking to prevent overlapping jobs.
"""
import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional

from backend.database import SessionLocal
from backend.services.policy_service import policy_service

logger = logging.getLogger("FootyFlow.PolicyScheduler")


class PolicyScheduler:
    """
    Manages periodic policy monitoring and ensures non-overlapping execution.
    """

    def __init__(self):
        self._lock = asyncio.Lock()
        self._is_running = False
        self._last_run_time: Optional[datetime] = None
        self._last_result: Optional[Dict[str, Any]] = None
        self._scheduled_task: Optional[asyncio.Task] = None

    @property
    def is_running(self) -> bool:
        return self._is_running

    @property
    def last_run_time(self) -> Optional[datetime]:
        return self._last_run_time

    @property
    def last_result(self) -> Optional[Dict[str, Any]]:
        return self._last_result

    async def trigger_collection(
        self,
        platform: Optional[str] = None,
        source_id: Optional[int] = None,
        run_interpretation: bool = True
    ) -> Dict[str, Any]:
        """
        Executes policy collection under a strict concurrency lock.
        If another collection is already underway, returns status 'already_running'.
        """
        if self._lock.locked():
            return {
                "status": "already_running",
                "message": "A policy collection process is currently active. Overlapping runs are prohibited.",
                "total_sources": 0,
                "sources_crawled": 0,
                "new_snapshots": 0,
                "unchanged_snapshots": 0,
                "errors": 0,
                "changes_detected": 0,
                "rules_generated": 0,
                "details": []
            }

        async with self._lock:
            self._is_running = True
            logger.info("Starting policy collection job (platform: %s, source_id: %s)...", platform or "all", source_id)
            try:
                db = SessionLocal()
                try:
                    result = await policy_service.collect_policies(
                        db=db,
                        platform=platform,
                        source_id=source_id,
                        run_interpretation=run_interpretation
                    )
                    self._last_run_time = datetime.now(timezone.utc)
                    self._last_result = result
                    return result
                finally:
                    db.close()
            except Exception as exc:
                logger.error("Policy collection job error: %s", exc, exc_info=True)
                return {
                    "status": "error",
                    "error": str(exc),
                    "total_sources": 0,
                    "sources_crawled": 0,
                    "new_snapshots": 0,
                    "unchanged_snapshots": 0,
                    "errors": 1,
                    "changes_detected": 0,
                    "rules_generated": 0,
                    "details": [{"error": str(exc)}]
                }
            finally:
                self._is_running = False


policy_scheduler = PolicyScheduler()

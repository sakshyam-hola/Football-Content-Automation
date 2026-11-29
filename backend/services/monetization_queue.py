"""
FootyFlow AI - Monetization Worker Queue (Phase 7 – Stage 3)
Thread-safe, bounded background execution queue for Monetization Guardian assessments.

Key features:
1. Hard capacity limits on pending jobs (MONETIZATION_MAX_QUEUE_SIZE).
2. Hard concurrency limits on executing workers (MONETIZATION_ASYNC_WORKERS).
3. Rejection with MonetizationQueueFullException when pending capacity is reached.
4. Guaranteed exact-once permit lifecycle:
   - Pending permit acquired before enqueue.
   - Pending permit released immediately upon worker execution start.
   - Active execution tracked during run and released in finally block.
   - Error in task submission immediately rolls back acquired pending permit.
5. Thread-safe status telemetry without private ThreadPoolExecutor attributes.
6. Independent database sessions for worker execution.
"""

import logging
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Callable, Dict, Any, Optional

from backend.config import settings
from backend.database import SessionLocal

logger = logging.getLogger("FootyFlow.MonetizationQueue")


class MonetizationQueueFullException(Exception):
    """Raised when the monetization worker queue exceeds maximum pending capacity."""

    def __init__(
        self,
        message: str = "Monetization assessment queue capacity reached. Please retry shortly.",
        status_code: int = 429,
        max_queue_size: int = 10,
        current_queue_length: int = 10,
    ):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.max_queue_size = max_queue_size
        self.current_queue_length = current_queue_length

    def to_dict(self) -> Dict[str, Any]:
        return {
            "error": "QueueFull",
            "message": self.message,
            "status_code": self.status_code,
            "max_queue_size": self.max_queue_size,
            "current_queue_length": self.current_queue_length,
        }


class MonetizationWorkerQueue:
    """
    Manages bounded asynchronous execution of monetization assessments.
    """

    def __init__(
        self,
        max_workers: Optional[int] = None,
        max_queue_size: Optional[int] = None,
    ):
        self.max_workers = max_workers if max_workers is not None else getattr(settings, "MONETIZATION_ASYNC_WORKERS", 2)
        self.max_queue_size = max_queue_size if max_queue_size is not None else getattr(settings, "MONETIZATION_MAX_QUEUE_SIZE", 10)

        self._lock = threading.Lock()
        self._pending_count: int = 0
        self._active_count: int = 0
        self._last_run: Optional[datetime] = None
        self._is_shutdown: bool = False

        self._executor = ThreadPoolExecutor(
            max_workers=self.max_workers,
            thread_name_prefix="MonetizationWorker",
        )
        logger.info(
            "MonetizationWorkerQueue initialized (workers: %d, max_pending: %d).",
            self.max_workers,
            self.max_queue_size,
        )

    def reserve_permit(self) -> None:
        """
        Atomically checks capacity and reserves a pending queue permit.
        Must be called before writing queued state to the database to prevent orphaned records.
        Raises MonetizationQueueFullException if capacity is reached.
        """
        with self._lock:
            if self._is_shutdown:
                raise RuntimeError("MonetizationWorkerQueue has been shut down.")

            if self._pending_count >= self.max_queue_size:
                logger.warning(
                    "Monetization queue full: %d/%d pending jobs. Rejecting new assessment reservation.",
                    self._pending_count,
                    self.max_queue_size,
                )
                raise MonetizationQueueFullException(
                    message=(
                        f"Monetization assessment queue capacity reached ({self.max_queue_size} pending). "
                        "Please retry shortly."
                    ),
                    max_queue_size=self.max_queue_size,
                    current_queue_length=self._pending_count,
                )

            self._pending_count += 1
            current_pending = self._pending_count

        logger.debug(
            "Reserved pending monetization queue permit. Current pending: %d/%d.",
            current_pending,
            self.max_queue_size,
        )

    def release_reserved_permit(self) -> None:
        """
        Rolls back a reserved pending permit if database operations fail before task submission.
        """
        with self._lock:
            self._pending_count = max(0, self._pending_count - 1)
            current_pending = self._pending_count
        logger.debug(
            "Released reserved monetization queue permit. Current pending: %d/%d.",
            current_pending,
            self.max_queue_size,
        )

    def submit_assessment(
        self,
        assessment_id: int,
        project_id: int,
        worker_fn: Callable[[int, int, Any], None],
        permit_already_acquired: bool = False,
    ) -> bool:
        """
        Submits an assessment for background analysis.
        If permit_already_acquired is False, acquires a pending permit atomically.
        Raises RuntimeError if the queue has been shut down.
        Raises MonetizationQueueFullException if capacity is reached.
        """
        with self._lock:
            if self._is_shutdown:
                raise RuntimeError("MonetizationWorkerQueue has been shut down.")

        if not permit_already_acquired:
            self.reserve_permit()

        logger.info(
            "Enqueued monetization assessment #%d (project #%d).",
            assessment_id,
            project_id,
        )

        try:
            self._executor.submit(
                self._worker_wrapper,
                assessment_id,
                project_id,
                worker_fn,
            )
            return True
        except Exception as exc:
            # Only roll back permit if submit_assessment acquired it itself.
            # If permit was already acquired by caller (e.g. enqueue_assessment),
            # the caller's error handler is responsible for releasing it.
            if not permit_already_acquired:
                self.release_reserved_permit()
            logger.error(
                "Failed to submit assessment #%d to worker pool: %s.",
                assessment_id,
                exc,
            )
            raise exc

    def _worker_wrapper(
        self,
        assessment_id: int,
        project_id: int,
        worker_fn: Callable[[int, int, Any], None],
    ) -> None:
        """
        Worker thread wrapper managing permit lifecycle and database session isolation.
        """
        # Release pending slot and claim active worker permit
        with self._lock:
            if self._is_shutdown:
                # If shutdown was initiated while in queue, release pending slot and exit cleanly
                self._pending_count = max(0, self._pending_count - 1)
                logger.warning(
                    "Worker wrapper skipping assessment #%d: queue has been shut down.",
                    assessment_id,
                )
                return

            self._pending_count = max(0, self._pending_count - 1)
            self._active_count += 1
            self._last_run = datetime.now(timezone.utc)
            active = self._active_count

        logger.info(
            "Worker started assessment #%d (project #%d). Active workers: %d/%d.",
            assessment_id,
            project_id,
            active,
            self.max_workers,
        )

        # Independent database session per thread
        db = SessionLocal()
        try:
            worker_fn(assessment_id, project_id, db)
        except Exception as exc:
            logger.error(
                "Unhandled error in monetization worker for assessment #%d: %s",
                assessment_id,
                exc,
                exc_info=True,
            )
        finally:
            db.close()
            with self._lock:
                self._active_count = max(0, self._active_count - 1)
                self._last_run = datetime.now(timezone.utc)
                remaining_active = self._active_count

            logger.info(
                "Worker completed assessment #%d. Active workers: %d/%d.",
                assessment_id,
                remaining_active,
                self.max_workers,
            )

    def get_status(self) -> Dict[str, Any]:
        """
        Returns thread-safe runtime telemetry for the worker queue.
        Does not access private ThreadPoolExecutor attributes.
        """
        with self._lock:
            return {
                "queue_length": self._pending_count,
                "active_jobs": self._active_count,
                "worker_capacity": self.max_workers,
                "max_queue_size": self.max_queue_size,
                "last_run": self._last_run.isoformat() if self._last_run else None,
                "is_shutdown": self._is_shutdown,
            }

    def shutdown(self, wait: bool = False, cancel_futures: bool = True) -> None:
        """
        Shuts down the executor and marks the queue as shut down.

        SHUTDOWN GUARANTEES & SEMANTICS:
        1. Non-terminating: Setting wait=False does NOT forcibly kill active worker threads.
           In Python, active threads run until their current work completes or until the host
           process exits.
        2. Non-blocking: wait=False returns immediately so FastAPI lifecycle shutdown is
           never held up or hung indefinitely.
        3. Pending task cancellation: cancel_futures=True prevents queued tasks that have
           not yet begun execution from starting.
        4. No orphaned running tasks: Any assessments left in 'queued' or 'running' status
           due to sudden process termination are recovered safely on next startup by
           recover_interrupted_assessments().
        5. New work rejection: Any subsequent calls to reserve_permit() or submit_assessment()
           immediately raise RuntimeError.
        """
        with self._lock:
            self._is_shutdown = True
            if cancel_futures:
                self._pending_count = 0
        try:
            self._executor.shutdown(wait=wait, cancel_futures=cancel_futures)
        except TypeError:
            # Python < 3.9 fallback
            self._executor.shutdown(wait=wait)
        logger.info(
            "MonetizationWorkerQueue shut down (wait=%s, cancel_futures=%s).",
            wait,
            cancel_futures,
        )


monetization_worker_queue = MonetizationWorkerQueue()

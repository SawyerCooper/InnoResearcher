"""Zero-dependency thread-safe three-state circuit breaker."""

from __future__ import annotations

import logging
import threading
import time
from typing import Any

logger = logging.getLogger(__name__)


class CircuitBreaker:
    """Three-state circuit breaker (CLOSED -> OPEN -> HALF_OPEN -> CLOSED)."""

    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"

    def __init__(
        self,
        name: str,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
    ) -> None:
        self.name = name
        self.failure_threshold = max(1, int(failure_threshold))
        self.recovery_timeout = float(recovery_timeout)
        self._lock = threading.Lock()
        self._state = self.CLOSED
        self._failure_count = 0
        self._opened_at = 0.0
        self._last_failure_wall = 0.0

    def _recovery_elapsed_unlocked(self) -> bool:
        if self._opened_at <= 0.0:
            return False
        return (time.monotonic() - self._opened_at) >= self.recovery_timeout

    @property
    def state(self) -> str:
        with self._lock:
            if self._state == self.OPEN and self._recovery_elapsed_unlocked():
                return self.HALF_OPEN
            return self._state

    @property
    def failure_count(self) -> int:
        with self._lock:
            return self._failure_count

    def can_execute(self) -> bool:
        with self._lock:
            if self._state == self.OPEN:
                if self._recovery_elapsed_unlocked():
                    self._state = self.HALF_OPEN
                    return True
                return False
            return True

    def record_success(self) -> None:
        with self._lock:
            if self._state != self.CLOSED:
                logger.info("CircuitBreaker '%s': %s -> closed", self.name, self._state)
            self._state = self.CLOSED
            self._failure_count = 0
            self._opened_at = 0.0

    def record_failure(self) -> None:
        with self._lock:
            self._last_failure_wall = time.time()
            self._failure_count += 1
            if self._state == self.HALF_OPEN or self._failure_count >= self.failure_threshold:
                if self._state != self.OPEN:
                    logger.warning(
                        "CircuitBreaker '%s': %s -> open (failures=%d)",
                        self.name,
                        self._state,
                        self._failure_count,
                    )
                self._state = self.OPEN
                self._opened_at = time.monotonic()

    def get_status(self) -> dict[str, Any]:
        with self._lock:
            current_state = (
                self.HALF_OPEN
                if self._state == self.OPEN and self._recovery_elapsed_unlocked()
                else self._state
            )
            return {
                "name": self.name,
                "state": current_state,
                "failure_count": self._failure_count,
                "failure_threshold": self.failure_threshold,
                "seconds_since_last_failure": (
                    round(time.time() - self._last_failure_wall, 1)
                    if self._last_failure_wall
                    else None
                ),
            }

    def reset(self) -> None:
        with self._lock:
            self._state = self.CLOSED
            self._failure_count = 0
            self._opened_at = 0.0
            self._last_failure_wall = 0.0


__all__ = ["CircuitBreaker"]

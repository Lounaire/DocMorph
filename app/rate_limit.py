"""Per-process, per-client fixed-window request limits."""

from threading import Lock
from time import monotonic


class RateLimiter:
    def __init__(self) -> None:
        self._windows: dict[tuple[str, str], tuple[float, int]] = {}
        self._lock = Lock()
        self._checks = 0

    def allow(
        self, client: str, path: str, limit: int, now: float | None = None
    ) -> bool:
        timestamp = monotonic() if now is None else now
        key = (client, path)
        with self._lock:
            self._checks += 1
            if self._checks % 256 == 0:
                self._windows = {
                    key: value
                    for key, value in self._windows.items()
                    if timestamp - value[0] < 60
                }
            start, count = self._windows.get(key, (timestamp, 0))
            if timestamp - start >= 60:
                start, count = timestamp, 0
            if count >= limit:
                return False
            self._windows[key] = (start, count + 1)
            return True

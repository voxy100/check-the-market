"""Tiny thread-safe TTL cache so many chat users don't burn API credits."""
from __future__ import annotations

import threading
import time
from typing import Any, Callable


class TTLCache:
    def __init__(self, clock: Callable[[], float] = time.monotonic, max_items: int = 512):
        self._clock = clock
        self._data: dict[Any, tuple[float, Any]] = {}
        self._lock = threading.Lock()
        self._max = max_items
        self.hits = 0
        self.misses = 0

    def get(self, key: Any) -> Any | None:
        with self._lock:
            row = self._data.get(key)
            if row and row[0] > self._clock():
                self.hits += 1
                return row[1]
            self.misses += 1
            return None

    def set(self, key: Any, value: Any, ttl: float) -> None:
        with self._lock:
            if len(self._data) >= self._max:
                now = self._clock()
                self._data = {k: v for k, v in self._data.items() if v[0] > now}
                if len(self._data) >= self._max:  # still full: drop oldest-expiring half
                    for k, _ in sorted(self._data.items(), key=lambda kv: kv[1][0])[: self._max // 2]:
                        self._data.pop(k, None)
            self._data[key] = (self._clock() + ttl, value)

    def get_or_set(self, key: Any, ttl: float, fn: Callable[[], Any]) -> Any:
        val = self.get(key)
        if val is not None:
            return val
        val = fn()
        self.set(key, val, ttl)
        return val

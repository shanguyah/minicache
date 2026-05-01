"""
MiniCache core engine.

Thread-safe in-memory key-value store with TTL support.
TTL eviction uses a min-heap for O(log n) scheduling.
"""

import time
import heapq
import threading
from typing import Any, Optional


class CacheEntry:
    __slots__ = ("value", "expires_at")

    def __init__(self, value: Any, expires_at: Optional[float] = None):
        self.value = value
        self.expires_at = expires_at  # None = no expiry

    def is_expired(self) -> bool:
        return self.expires_at is not None and time.monotonic() > self.expires_at


class MiniCache:
    def __init__(self):
        self._store: dict[str, CacheEntry] = {}
        self._ttl_heap: list[tuple[float, str]] = []  # (expires_at, key)
        self._lock = threading.RLock()

    # ------------------------------------------------------------------ #
    # Public API                                                           #
    # ------------------------------------------------------------------ #

    def set(self, key: str, value: str, ttl: Optional[int] = None) -> None:
        """Set a key. Optional ttl in seconds."""
        expires_at = time.monotonic() + ttl if ttl is not None else None
        with self._lock:
            self._store[key] = CacheEntry(value, expires_at)
            if expires_at is not None:
                heapq.heappush(self._ttl_heap, (expires_at, key))

    def get(self, key: str) -> Optional[str]:
        """Return value or None if missing / expired."""
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            if entry.is_expired():
                del self._store[key]
                return None
            return entry.value

    def delete(self, key: str) -> int:
        """Delete a key. Returns 1 if deleted, 0 if not found."""
        with self._lock:
            return 1 if self._store.pop(key, None) is not None else 0

    def ttl(self, key: str) -> int:
        """
        Returns:
          remaining seconds  — key exists and has TTL
          -1                 — key exists, no TTL
          -2                 — key not found / expired
        """
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return -2
            if entry.is_expired():
                del self._store[key]
                return -2
            if entry.expires_at is None:
                return -1
            remaining = entry.expires_at - time.monotonic()
            return max(0, int(remaining))

    def keys(self) -> list[str]:
        """Return all non-expired keys."""
        with self._lock:
            self._evict_expired()
            return list(self._store.keys())

    def flush(self) -> None:
        """Remove all keys."""
        with self._lock:
            self._store.clear()
            self._ttl_heap.clear()

    def size(self) -> int:
        with self._lock:
            self._evict_expired()
            return len(self._store)

    # ------------------------------------------------------------------ #
    # Internal                                                             #
    # ------------------------------------------------------------------ #

    def _evict_expired(self) -> None:
        """Lazy eviction: purge entries whose TTL has elapsed."""
        now = time.monotonic()
        while self._ttl_heap and self._ttl_heap[0][0] <= now:
            _, key = heapq.heappop(self._ttl_heap)
            entry = self._store.get(key)
            if entry and entry.is_expired():
                del self._store[key]

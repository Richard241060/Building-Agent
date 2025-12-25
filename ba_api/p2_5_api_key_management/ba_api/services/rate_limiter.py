"""Rate limiting service with per-key limits."""
from typing import Dict
from datetime import datetime, timedelta
from collections import defaultdict
import threading


class RateLimiter:
    """Per-key rate limiter with hourly windows."""

    def __init__(self):
        """Initialize rate limiter."""
        self._counters: Dict[str, Dict[str, int]] = defaultdict(lambda: {"count": 0, "reset_time": 0})
        self._lock = threading.Lock()

    def check_rate_limit(self, api_key: str, limit: int) -> bool:
        """
        Check if API key has exceeded its rate limit.

        Args:
            api_key: The API key to check
            limit: Requests per hour limit

        Returns:
            True if within limit, False if exceeded
        """
        with self._lock:
            current_time = datetime.now()
            key_data = self._counters[api_key]

            # Reset counter if hour has passed
            if key_data["reset_time"] < current_time.timestamp():
                key_data["count"] = 0
                key_data["reset_time"] = (current_time + timedelta(hours=1)).timestamp()

            # Check limit
            if key_data["count"] >= limit:
                return False

            # Increment counter
            key_data["count"] += 1
            return True

    def get_remaining(self, api_key: str, limit: int) -> int:
        """
        Get remaining requests for an API key.

        Args:
            api_key: The API key to check
            limit: Requests per hour limit

        Returns:
            Number of remaining requests
        """
        with self._lock:
            current_time = datetime.now()
            key_data = self._counters[api_key]

            # Reset counter if hour has passed
            if key_data["reset_time"] < current_time.timestamp():
                return limit

            return max(0, limit - key_data["count"])

    def reset_counter(self, api_key: str) -> None:
        """
        Reset rate limit counter for an API key.

        Args:
            api_key: The API key to reset
        """
        with self._lock:
            if api_key in self._counters:
                del self._counters[api_key]


rate_limiter = RateLimiter()
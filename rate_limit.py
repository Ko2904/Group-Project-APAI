"""Usage limits that protect the external APIs behind the Vacation Planner.

Two layers are used:

* A per-session limit (cooldown + hourly cap) stops a single browser tab from
  spamming requests. It lives in ``st.session_state`` and can therefore be
  bypassed by opening new sessions.
* An app-wide limit shared by every session (via ``st.cache_resource``) puts a
  hard ceiling on how many plans - and therefore external API calls - the whole
  app can run per minute and per day, no matter how many sessions exist.
"""

from collections import deque
import threading
import time

import streamlit as st

# Per-session limits.
SESSION_COOLDOWN_SECONDS = 3
SESSION_MAX_PER_HOUR = 20

# App-wide limits shared by all users.
GLOBAL_MAX_PER_MINUTE = 30
GLOBAL_MAX_PER_DAY = 1000

# Input limits.
MAX_QUERY_CHARS = 300
MAX_DEPARTURE_CHARS = 100

_SESSION_STATE_KEY = "vacation_planner_rate_limiter"


class SlidingWindowLimiter:
    """Allow at most ``max_events`` per ``window_seconds`` for each configured window."""

    def __init__(self, limits: list[tuple[int, float]], clock=time.monotonic):
        if not limits:
            raise ValueError("At least one limit is required.")
        self._limits = sorted(limits, key=lambda limit: limit[1])
        self._longest_window = self._limits[-1][1]
        self._events: deque[float] = deque()
        self._lock = threading.Lock()
        self._clock = clock

    def _forget_old_events(self, now: float) -> None:
        while self._events and now - self._events[0] >= self._longest_window:
            self._events.popleft()

    def _retry_after(self, now: float) -> float | None:
        self._forget_old_events(now)
        wait = 0.0
        for max_events, window_seconds in self._limits:
            in_window = [event for event in self._events if now - event < window_seconds]
            if len(in_window) >= max_events:
                # The oldest event that still counts must leave the window first.
                oldest_counted = in_window[len(in_window) - max_events]
                wait = max(wait, window_seconds - (now - oldest_counted))
        return wait if wait > 0 else None

    def retry_after(self) -> float | None:
        """Seconds until the next event is allowed, or ``None`` if allowed now."""
        with self._lock:
            return self._retry_after(self._clock())

    def record(self) -> None:
        with self._lock:
            self._events.append(self._clock())

    def try_acquire(self) -> float | None:
        """Atomically check and record. Returns ``None`` on success, else seconds to wait."""
        with self._lock:
            now = self._clock()
            wait = self._retry_after(now)
            if wait is None:
                self._events.append(now)
            return wait


@st.cache_resource
def _global_limiter() -> SlidingWindowLimiter:
    # cache_resource returns the same object to every session of this server process.
    return SlidingWindowLimiter([(GLOBAL_MAX_PER_MINUTE, 60), (GLOBAL_MAX_PER_DAY, 86400)])


def _session_limiter() -> SlidingWindowLimiter:
    if _SESSION_STATE_KEY not in st.session_state:
        st.session_state[_SESSION_STATE_KEY] = SlidingWindowLimiter(
            [(1, SESSION_COOLDOWN_SECONDS), (SESSION_MAX_PER_HOUR, 3600)]
        )
    return st.session_state[_SESSION_STATE_KEY]


def _format_wait(seconds: float) -> str:
    seconds = max(1, round(seconds))
    if seconds < 60:
        return f"{seconds} second{'s' if seconds != 1 else ''}"
    minutes = -(-seconds // 60)
    if minutes < 60:
        return f"{minutes} minute{'s' if minutes != 1 else ''}"
    hours = -(-minutes // 60)
    return f"{hours} hour{'s' if hours != 1 else ''}"


def check_planner_request(query: str, departure: str) -> str | None:
    """Return a user-facing refusal message, or ``None`` if the plan may run.

    Only successful checks count against the limits.
    """
    if len(query) > MAX_QUERY_CHARS:
        return f"Please keep your request under {MAX_QUERY_CHARS} characters."
    if len(departure) > MAX_DEPARTURE_CHARS:
        return f"Please keep the departure location under {MAX_DEPARTURE_CHARS} characters."

    session_limiter = _session_limiter()
    wait = session_limiter.retry_after()
    if wait is not None:
        return f"You're sending requests too quickly. Please try again in {_format_wait(wait)}."

    wait = _global_limiter().try_acquire()
    if wait is not None:
        return (
            "The Vacation Planner has reached its usage limit for now. "
            f"Please try again in {_format_wait(wait)}."
        )

    session_limiter.record()
    return None

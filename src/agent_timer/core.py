"""Named wall-clock timers for measuring LLM agent step latency.

Example::

    from agent_timer import AgentTimer

    timer = AgentTimer()
    timer.start("llm_call")
    # ... do work ...
    elapsed = timer.stop("llm_call")
    print(f"LLM call took {elapsed:.3f}s")

    # Lap timers
    timer.start("pipeline")
    timer.lap("pipeline")   # record lap
    timer.lap("pipeline")   # record another lap
    timer.stop("pipeline")
    print(timer.lap_durations("pipeline"))  # durations between laps
"""

from __future__ import annotations

import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class TimerState(str, Enum):
    """Current state of a timer."""

    IDLE = "idle"
    RUNNING = "running"
    STOPPED = "stopped"


class TimerError(Exception):
    """Raised for invalid timer operations."""


@dataclass
class _TimerEntry:
    """Internal timer state."""

    name: str
    state: TimerState = TimerState.IDLE
    start_time: float | None = None
    stop_time: float | None = None
    _accumulated: float = 0.0  # seconds accumulated before last stop
    _lap_times: list[float] = field(default_factory=list)  # absolute timestamps
    _lap_calls: int = 0  # number of explicit lap() calls


class AgentTimer:
    """Collection of named wall-clock timers.

    Timers are identified by name and can be started, stopped, lapped,
    and reset independently.

    Example::

        timer = AgentTimer()
        timer.start("fetch")
        # ... do work ...
        elapsed = timer.stop("fetch")
        print(timer.summary())
    """

    def __init__(self) -> None:
        self._timers: dict[str, _TimerEntry] = {}

    # ------------------------------------------------------------------
    # Control
    # ------------------------------------------------------------------

    def start(self, name: str) -> AgentTimer:
        """Start (or restart) a named timer.

        If the timer is already running it is reset and restarted.
        If stopped, it is restarted from zero.

        Args:
            name: Timer identifier.

        Returns:
            ``self`` for chaining.
        """
        now = time.monotonic()
        if name not in self._timers:
            self._timers[name] = _TimerEntry(name=name)
        entry = self._timers[name]
        entry.state = TimerState.RUNNING
        entry.start_time = now
        entry.stop_time = None
        entry._accumulated = 0.0
        entry._lap_times = [now]
        entry._lap_calls = 0
        return self

    def stop(self, name: str) -> float:
        """Stop a named timer and return total elapsed seconds.

        Args:
            name: Timer identifier.

        Returns:
            Elapsed time in seconds.

        Raises:
            :class:`TimerError` if the timer is not running.
            :class:`KeyError` if the timer does not exist.
        """
        entry = self._get_or_raise(name)
        if entry.state != TimerState.RUNNING:
            raise TimerError(f"Timer {name!r} is not running (state={entry.state})")
        now = time.monotonic()
        entry.stop_time = now
        entry._accumulated += now - entry.start_time  # type: ignore[operator]
        entry.state = TimerState.STOPPED
        # Record the stop instant as a final lap boundary so that the time
        # between the last lap() and stop() is captured by lap_durations().
        # Without this the trailing segment (often a whole pipeline step) would
        # be silently dropped. We only do this when at least one explicit lap()
        # has been recorded, otherwise stop() would manufacture a spurious lap.
        if len(entry._lap_times) > 1:
            entry._lap_times.append(now)
        return entry._accumulated

    def lap(self, name: str) -> float:
        """Record a lap checkpoint and return elapsed since the last lap/start.

        The timer must be running.

        Args:
            name: Timer identifier.

        Returns:
            Seconds since the previous lap (or start if no prior lap).

        Raises:
            :class:`TimerError` if the timer is not running.
            :class:`KeyError` if the timer does not exist.
        """
        entry = self._get_or_raise(name)
        if entry.state != TimerState.RUNNING:
            raise TimerError(f"Timer {name!r} is not running (state={entry.state})")
        now = time.monotonic()
        last = entry._lap_times[-1] if entry._lap_times else entry.start_time
        duration = now - (last or now)
        entry._lap_times.append(now)
        entry._lap_calls += 1
        return duration

    def reset(self, name: str) -> AgentTimer:
        """Reset a timer to idle state.

        Creates the timer if it does not exist.

        Returns:
            ``self`` for chaining.
        """
        self._timers[name] = _TimerEntry(name=name)
        return self

    @contextmanager
    def measure(self, name: str) -> Iterator[AgentTimer]:
        """Context manager that starts a timer on entry and stops it on exit.

        The timer is stopped even if the wrapped block raises, so the measured
        duration is always recorded. This removes the ``try``/``finally``
        boilerplate around :meth:`start` and :meth:`stop`.

        Example::

            timer = AgentTimer()
            with timer.measure("llm_call"):
                ...  # call your LLM
            print(timer.elapsed("llm_call"))

        Args:
            name: Timer identifier.

        Yields:
            ``self`` so laps can be recorded inside the block.
        """
        self.start(name)
        try:
            yield self
        finally:
            # Guard against the timer having been stopped or reset inside the
            # block; only stop if it is still running.
            entry = self._timers.get(name)
            if entry is not None and entry.state == TimerState.RUNNING:
                self.stop(name)

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    def elapsed(self, name: str) -> float:
        """Return elapsed seconds for a timer.

        - If running: seconds since :meth:`start`.
        - If stopped: total accumulated seconds.
        - If idle: ``0.0``.

        Args:
            name: Timer identifier.

        Raises:
            :class:`KeyError` if the timer does not exist.
        """
        entry = self._get_or_raise(name)
        if entry.state == TimerState.RUNNING:
            return entry._accumulated + (time.monotonic() - entry.start_time)  # type: ignore[operator]
        return entry._accumulated

    def state(self, name: str) -> TimerState:
        """Return the :class:`TimerState` of a named timer.

        Raises:
            :class:`KeyError` if the timer does not exist.
        """
        return self._get_or_raise(name).state

    def is_running(self, name: str) -> bool:
        """``True`` if the named timer is currently running.

        Raises:
            :class:`KeyError` if the timer does not exist.
        """
        return self._get_or_raise(name).state == TimerState.RUNNING

    def lap_durations(self, name: str) -> list[float]:
        """Return a list of durations between consecutive lap checkpoints.

        The first lap duration is from start to the first lap call. Once the
        timer has been stopped, the trailing segment between the last
        :meth:`lap` and :meth:`stop` is included as the final duration, so the
        durations of all recorded steps add up to the total elapsed time.

        An empty list is returned if no :meth:`lap` calls were made.

        Raises:
            :class:`KeyError` if the timer does not exist.
        """
        entry = self._get_or_raise(name)
        times = entry._lap_times
        if len(times) < 2:
            return []
        return [times[i] - times[i - 1] for i in range(1, len(times))]

    def lap_count(self, name: str) -> int:
        """Number of explicit :meth:`lap` calls made on the named timer.

        The final boundary recorded by :meth:`stop` is *not* counted as a lap.

        Raises:
            :class:`KeyError` if the timer does not exist.
        """
        return self._get_or_raise(name)._lap_calls

    def has(self, name: str) -> bool:
        """``True`` if a timer with *name* exists."""
        return name in self._timers

    def names(self) -> list[str]:
        """Sorted list of timer names."""
        return sorted(self._timers)

    def count(self) -> int:
        """Number of timers."""
        return len(self._timers)

    def summary(self) -> dict[str, Any]:
        """Return a dict of ``{name: elapsed_seconds}`` for all timers."""
        result: dict[str, Any] = {}
        for name, entry in self._timers.items():
            if entry.state == TimerState.RUNNING:
                result[name] = entry._accumulated + (
                    time.monotonic() - entry.start_time  # type: ignore[operator]
                )
            else:
                result[name] = entry._accumulated
        return result

    # ------------------------------------------------------------------
    # Remove / clear
    # ------------------------------------------------------------------

    def remove(self, name: str) -> AgentTimer:
        """Remove a timer by name (no-op if not present).

        Returns:
            ``self`` for chaining.
        """
        self._timers.pop(name, None)
        return self

    def clear(self) -> AgentTimer:
        """Remove all timers.

        Returns:
            ``self`` for chaining.
        """
        self._timers.clear()
        return self

    # ------------------------------------------------------------------
    # Dunder
    # ------------------------------------------------------------------

    def __len__(self) -> int:
        return self.count()

    def __repr__(self) -> str:
        return f"AgentTimer(count={self.count()})"

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _get_or_raise(self, name: str) -> _TimerEntry:
        if name not in self._timers:
            raise KeyError(f"Timer {name!r} not found")
        return self._timers[name]

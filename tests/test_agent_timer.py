"""Tests for agent_timer."""

from __future__ import annotations

import time

import pytest

from agent_timer import AgentTimer, TimerError, TimerState

# ---------------------------------------------------------------------------
# Basic start / stop
# ---------------------------------------------------------------------------


def test_start_stop_returns_elapsed():
    t = AgentTimer()
    t.start("a")
    time.sleep(0.02)
    elapsed = t.stop("a")
    assert elapsed >= 0.015


def test_stop_state_is_stopped():
    t = AgentTimer()
    t.start("a")
    t.stop("a")
    assert t.state("a") == TimerState.STOPPED


def test_start_state_is_running():
    t = AgentTimer()
    t.start("a")
    assert t.state("a") == TimerState.RUNNING


def test_is_running_true():
    t = AgentTimer()
    t.start("a")
    assert t.is_running("a") is True


def test_is_running_false_after_stop():
    t = AgentTimer()
    t.start("a")
    t.stop("a")
    assert t.is_running("a") is False


def test_stop_not_running_raises():
    t = AgentTimer()
    t.start("a")
    t.stop("a")
    with pytest.raises(TimerError):
        t.stop("a")


def test_stop_idle_raises():
    t = AgentTimer()
    t.reset("a")
    with pytest.raises(TimerError):
        t.stop("a")


def test_start_returns_self():
    t = AgentTimer()
    assert t.start("a") is t


# ---------------------------------------------------------------------------
# elapsed()
# ---------------------------------------------------------------------------


def test_elapsed_running():
    t = AgentTimer()
    t.start("a")
    time.sleep(0.02)
    e = t.elapsed("a")
    assert e >= 0.015


def test_elapsed_stopped():
    t = AgentTimer()
    t.start("a")
    time.sleep(0.02)
    expected = t.stop("a")
    assert t.elapsed("a") == pytest.approx(expected, abs=1e-6)


def test_elapsed_idle_is_zero():
    t = AgentTimer()
    t.reset("a")
    assert t.elapsed("a") == 0.0


def test_elapsed_missing_raises():
    t = AgentTimer()
    with pytest.raises(KeyError):
        t.elapsed("missing")


# ---------------------------------------------------------------------------
# restart
# ---------------------------------------------------------------------------


def test_restart_resets_elapsed():
    t = AgentTimer()
    t.start("a")
    time.sleep(0.02)
    t.start("a")  # restart
    time.sleep(0.02)
    elapsed = t.stop("a")
    # Should only count from the restart, not from original start
    assert elapsed < 0.06


# ---------------------------------------------------------------------------
# reset()
# ---------------------------------------------------------------------------


def test_reset_running_makes_idle():
    t = AgentTimer()
    t.start("a")
    t.reset("a")
    assert t.state("a") == TimerState.IDLE


def test_reset_creates_timer():
    t = AgentTimer()
    assert not t.has("x")
    t.reset("x")
    assert t.has("x")
    assert t.state("x") == TimerState.IDLE


def test_reset_returns_self():
    t = AgentTimer()
    assert t.reset("a") is t


# ---------------------------------------------------------------------------
# lap()
# ---------------------------------------------------------------------------


def test_lap_returns_positive_duration():
    t = AgentTimer()
    t.start("a")
    time.sleep(0.02)
    duration = t.lap("a")
    assert duration >= 0.015


def test_lap_count():
    t = AgentTimer()
    t.start("a")
    t.lap("a")
    t.lap("a")
    assert t.lap_count("a") == 2


def test_lap_durations_length():
    t = AgentTimer()
    t.start("a")
    t.lap("a")
    t.lap("a")
    t.lap("a")
    durations = t.lap_durations("a")
    assert len(durations) == 3


def test_lap_durations_positive():
    t = AgentTimer()
    t.start("a")
    time.sleep(0.01)
    t.lap("a")
    time.sleep(0.01)
    t.lap("a")
    for d in t.lap_durations("a"):
        assert d >= 0


def test_lap_not_running_raises():
    t = AgentTimer()
    t.start("a")
    t.stop("a")
    with pytest.raises(TimerError):
        t.lap("a")


def test_lap_missing_raises():
    t = AgentTimer()
    with pytest.raises(KeyError):
        t.lap("missing")


def test_lap_count_zero_when_none():
    t = AgentTimer()
    t.start("a")
    assert t.lap_count("a") == 0


def test_lap_durations_empty_when_none():
    t = AgentTimer()
    t.start("a")
    assert t.lap_durations("a") == []


# ---------------------------------------------------------------------------
# has / names / count / len
# ---------------------------------------------------------------------------


def test_has_existing():
    t = AgentTimer()
    t.start("a")
    assert t.has("a") is True


def test_has_missing():
    t = AgentTimer()
    assert t.has("missing") is False


def test_names_sorted():
    t = AgentTimer()
    t.start("c")
    t.start("a")
    t.start("b")
    assert t.names() == ["a", "b", "c"]


def test_count():
    t = AgentTimer()
    t.start("a")
    t.start("b")
    assert t.count() == 2


def test_len():
    t = AgentTimer()
    t.start("x")
    assert len(t) == 1


# ---------------------------------------------------------------------------
# summary()
# ---------------------------------------------------------------------------


def test_summary_keys():
    t = AgentTimer()
    t.start("a")
    t.start("b")
    t.stop("b")
    s = t.summary()
    assert "a" in s
    assert "b" in s


def test_summary_values_non_negative():
    t = AgentTimer()
    t.start("a")
    t.stop("a")
    s = t.summary()
    assert s["a"] >= 0


def test_summary_running_timer_has_elapsed():
    t = AgentTimer()
    t.start("a")
    time.sleep(0.02)
    s = t.summary()
    assert s["a"] >= 0.015


# ---------------------------------------------------------------------------
# remove / clear
# ---------------------------------------------------------------------------


def test_remove_existing():
    t = AgentTimer()
    t.start("a")
    t.remove("a")
    assert not t.has("a")


def test_remove_missing_is_noop():
    t = AgentTimer()
    t.remove("nonexistent")
    assert t.count() == 0


def test_remove_returns_self():
    t = AgentTimer()
    assert t.remove("x") is t


def test_clear():
    t = AgentTimer()
    t.start("a")
    t.start("b")
    t.clear()
    assert t.count() == 0


def test_clear_returns_self():
    t = AgentTimer()
    assert t.clear() is t


# ---------------------------------------------------------------------------
# repr
# ---------------------------------------------------------------------------


def test_repr():
    t = AgentTimer()
    t.start("a")
    assert "count=1" in repr(t)


# ---------------------------------------------------------------------------
# Multiple independent timers
# ---------------------------------------------------------------------------


def test_multiple_timers_independent():
    t = AgentTimer()
    t.start("x")
    t.start("y")
    time.sleep(0.02)
    ex = t.stop("x")
    time.sleep(0.02)
    ey = t.stop("y")
    assert ey > ex  # y ran longer


def test_state_missing_raises():
    t = AgentTimer()
    with pytest.raises(KeyError):
        t.state("missing")


def test_is_running_missing_raises():
    t = AgentTimer()
    with pytest.raises(KeyError):
        t.is_running("missing")


def test_lap_count_missing_raises():
    t = AgentTimer()
    with pytest.raises(KeyError):
        t.lap_count("missing")


def test_lap_durations_missing_raises():
    t = AgentTimer()
    with pytest.raises(KeyError):
        t.lap_durations("missing")

"""Tests for agent_timer using the standard-library unittest framework.

Run with::

    python3 -m unittest discover -s tests
"""

from __future__ import annotations

import os
import sys
import time
import unittest

# Make ``src/`` importable without an editable install so the tests run
# against the real package in any environment (e.g. plain ``unittest``).
sys.path.insert(
    0,
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"),
)

from agent_timer import AgentTimer, TimerError, TimerState  # noqa: E402


class StartStopTests(unittest.TestCase):
    def test_start_stop_returns_elapsed(self):
        t = AgentTimer()
        t.start("a")
        time.sleep(0.02)
        elapsed = t.stop("a")
        self.assertGreaterEqual(elapsed, 0.015)

    def test_stop_state_is_stopped(self):
        t = AgentTimer()
        t.start("a")
        t.stop("a")
        self.assertEqual(t.state("a"), TimerState.STOPPED)

    def test_start_state_is_running(self):
        t = AgentTimer()
        t.start("a")
        self.assertEqual(t.state("a"), TimerState.RUNNING)

    def test_is_running_true(self):
        t = AgentTimer()
        t.start("a")
        self.assertIs(t.is_running("a"), True)

    def test_is_running_false_after_stop(self):
        t = AgentTimer()
        t.start("a")
        t.stop("a")
        self.assertIs(t.is_running("a"), False)

    def test_stop_not_running_raises(self):
        t = AgentTimer()
        t.start("a")
        t.stop("a")
        with self.assertRaises(TimerError):
            t.stop("a")

    def test_stop_idle_raises(self):
        t = AgentTimer()
        t.reset("a")
        with self.assertRaises(TimerError):
            t.stop("a")

    def test_stop_missing_raises(self):
        t = AgentTimer()
        with self.assertRaises(KeyError):
            t.stop("missing")

    def test_start_returns_self(self):
        t = AgentTimer()
        self.assertIs(t.start("a"), t)


class ElapsedTests(unittest.TestCase):
    def test_elapsed_running(self):
        t = AgentTimer()
        t.start("a")
        time.sleep(0.02)
        self.assertGreaterEqual(t.elapsed("a"), 0.015)

    def test_elapsed_stopped(self):
        t = AgentTimer()
        t.start("a")
        time.sleep(0.02)
        expected = t.stop("a")
        self.assertAlmostEqual(t.elapsed("a"), expected, delta=1e-6)

    def test_elapsed_idle_is_zero(self):
        t = AgentTimer()
        t.reset("a")
        self.assertEqual(t.elapsed("a"), 0.0)

    def test_elapsed_missing_raises(self):
        t = AgentTimer()
        with self.assertRaises(KeyError):
            t.elapsed("missing")


class RestartTests(unittest.TestCase):
    def test_restart_resets_elapsed(self):
        t = AgentTimer()
        t.start("a")
        time.sleep(0.02)
        t.start("a")  # restart
        time.sleep(0.02)
        elapsed = t.stop("a")
        # Should only count from the restart, not from the original start.
        self.assertLess(elapsed, 0.06)

    def test_restart_clears_laps(self):
        t = AgentTimer()
        t.start("a")
        t.lap("a")
        t.lap("a")
        t.start("a")  # restart should clear lap history
        self.assertEqual(t.lap_count("a"), 0)
        self.assertEqual(t.lap_durations("a"), [])


class ResetTests(unittest.TestCase):
    def test_reset_running_makes_idle(self):
        t = AgentTimer()
        t.start("a")
        t.reset("a")
        self.assertEqual(t.state("a"), TimerState.IDLE)

    def test_reset_creates_timer(self):
        t = AgentTimer()
        self.assertFalse(t.has("x"))
        t.reset("x")
        self.assertTrue(t.has("x"))
        self.assertEqual(t.state("x"), TimerState.IDLE)

    def test_reset_returns_self(self):
        t = AgentTimer()
        self.assertIs(t.reset("a"), t)


class LapTests(unittest.TestCase):
    def test_lap_returns_positive_duration(self):
        t = AgentTimer()
        t.start("a")
        time.sleep(0.02)
        duration = t.lap("a")
        self.assertGreaterEqual(duration, 0.015)

    def test_lap_count(self):
        t = AgentTimer()
        t.start("a")
        t.lap("a")
        t.lap("a")
        self.assertEqual(t.lap_count("a"), 2)

    def test_lap_durations_length(self):
        t = AgentTimer()
        t.start("a")
        t.lap("a")
        t.lap("a")
        t.lap("a")
        self.assertEqual(len(t.lap_durations("a")), 3)

    def test_lap_durations_positive(self):
        t = AgentTimer()
        t.start("a")
        time.sleep(0.01)
        t.lap("a")
        time.sleep(0.01)
        t.lap("a")
        for d in t.lap_durations("a"):
            self.assertGreaterEqual(d, 0)

    def test_lap_not_running_raises(self):
        t = AgentTimer()
        t.start("a")
        t.stop("a")
        with self.assertRaises(TimerError):
            t.lap("a")

    def test_lap_missing_raises(self):
        t = AgentTimer()
        with self.assertRaises(KeyError):
            t.lap("missing")

    def test_lap_count_zero_when_none(self):
        t = AgentTimer()
        t.start("a")
        self.assertEqual(t.lap_count("a"), 0)

    def test_lap_durations_empty_when_none(self):
        t = AgentTimer()
        t.start("a")
        self.assertEqual(t.lap_durations("a"), [])

    def test_stop_records_final_segment(self):
        # Regression: the segment between the last lap() and stop() must be
        # included in lap_durations so per-step latencies are not dropped.
        t = AgentTimer()
        t.start("p")
        time.sleep(0.01)
        t.lap("p")
        time.sleep(0.01)
        t.lap("p")
        time.sleep(0.01)
        t.stop("p")
        durations = t.lap_durations("p")
        # 2 explicit laps -> 3 reported step durations after stop().
        self.assertEqual(len(durations), 3)
        # lap_count counts explicit laps only, not the stop boundary.
        self.assertEqual(t.lap_count("p"), 2)

    def test_lap_durations_sum_matches_total_after_stop(self):
        t = AgentTimer()
        t.start("p")
        time.sleep(0.01)
        t.lap("p")
        time.sleep(0.01)
        total = t.stop("p")
        self.assertAlmostEqual(sum(t.lap_durations("p")), total, delta=1e-6)

    def test_stop_without_laps_adds_no_segment(self):
        t = AgentTimer()
        t.start("p")
        t.stop("p")
        self.assertEqual(t.lap_durations("p"), [])
        self.assertEqual(t.lap_count("p"), 0)

    def test_lap_count_missing_raises(self):
        t = AgentTimer()
        with self.assertRaises(KeyError):
            t.lap_count("missing")

    def test_lap_durations_missing_raises(self):
        t = AgentTimer()
        with self.assertRaises(KeyError):
            t.lap_durations("missing")


class MeasureContextManagerTests(unittest.TestCase):
    def test_measure_records_elapsed(self):
        t = AgentTimer()
        with t.measure("block"):
            time.sleep(0.02)
        self.assertGreaterEqual(t.elapsed("block"), 0.015)
        self.assertEqual(t.state("block"), TimerState.STOPPED)

    def test_measure_stops_on_exception(self):
        t = AgentTimer()
        with self.assertRaises(ValueError):
            with t.measure("boom"):
                raise ValueError("boom")
        # Timer must still be stopped despite the exception.
        self.assertEqual(t.state("boom"), TimerState.STOPPED)

    def test_measure_yields_timer_for_laps(self):
        t = AgentTimer()
        with t.measure("pipe") as inner:
            self.assertIs(inner, t)
            time.sleep(0.005)
            inner.lap("pipe")
            time.sleep(0.005)
        # one explicit lap + final stop boundary -> 2 step durations.
        self.assertEqual(len(t.lap_durations("pipe")), 2)

    def test_measure_tolerates_manual_stop_inside(self):
        t = AgentTimer()
        with t.measure("x"):
            t.stop("x")  # stop early inside the block
        # Should not raise on exit even though already stopped.
        self.assertEqual(t.state("x"), TimerState.STOPPED)


class CollectionTests(unittest.TestCase):
    def test_has_existing(self):
        t = AgentTimer()
        t.start("a")
        self.assertIs(t.has("a"), True)

    def test_has_missing(self):
        t = AgentTimer()
        self.assertIs(t.has("missing"), False)

    def test_names_sorted(self):
        t = AgentTimer()
        t.start("c")
        t.start("a")
        t.start("b")
        self.assertEqual(t.names(), ["a", "b", "c"])

    def test_count(self):
        t = AgentTimer()
        t.start("a")
        t.start("b")
        self.assertEqual(t.count(), 2)

    def test_len(self):
        t = AgentTimer()
        t.start("x")
        self.assertEqual(len(t), 1)


class SummaryTests(unittest.TestCase):
    def test_summary_keys(self):
        t = AgentTimer()
        t.start("a")
        t.start("b")
        t.stop("b")
        s = t.summary()
        self.assertIn("a", s)
        self.assertIn("b", s)

    def test_summary_values_non_negative(self):
        t = AgentTimer()
        t.start("a")
        t.stop("a")
        self.assertGreaterEqual(t.summary()["a"], 0)

    def test_summary_running_timer_has_elapsed(self):
        t = AgentTimer()
        t.start("a")
        time.sleep(0.02)
        self.assertGreaterEqual(t.summary()["a"], 0.015)


class RemoveClearTests(unittest.TestCase):
    def test_remove_existing(self):
        t = AgentTimer()
        t.start("a")
        t.remove("a")
        self.assertFalse(t.has("a"))

    def test_remove_missing_is_noop(self):
        t = AgentTimer()
        t.remove("nonexistent")
        self.assertEqual(t.count(), 0)

    def test_remove_returns_self(self):
        t = AgentTimer()
        self.assertIs(t.remove("x"), t)

    def test_clear(self):
        t = AgentTimer()
        t.start("a")
        t.start("b")
        t.clear()
        self.assertEqual(t.count(), 0)

    def test_clear_returns_self(self):
        t = AgentTimer()
        self.assertIs(t.clear(), t)


class MiscTests(unittest.TestCase):
    def test_repr(self):
        t = AgentTimer()
        t.start("a")
        self.assertIn("count=1", repr(t))

    def test_multiple_timers_independent(self):
        t = AgentTimer()
        t.start("x")
        t.start("y")
        time.sleep(0.02)
        ex = t.stop("x")
        time.sleep(0.02)
        ey = t.stop("y")
        self.assertGreater(ey, ex)  # y ran longer

    def test_state_missing_raises(self):
        t = AgentTimer()
        with self.assertRaises(KeyError):
            t.state("missing")

    def test_is_running_missing_raises(self):
        t = AgentTimer()
        with self.assertRaises(KeyError):
            t.is_running("missing")


if __name__ == "__main__":
    unittest.main()

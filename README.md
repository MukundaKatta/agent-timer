# agent-timer

Named wall-clock timers for measuring LLM agent step latency. Track how long
each step in your agent pipeline takes with **zero runtime dependencies** —
`agent-timer` is pure standard-library Python.

- Multiple independent timers identified by name.
- Start / stop / restart, plus `lap()` checkpoints for multi-step pipelines.
- A `measure()` context manager that stops the timer even when the block raises.
- Monotonic clock under the hood, so results are unaffected by system clock changes.

## Install

```bash
pip install agent-timer
```

Requires Python 3.9+.

## Usage

```python
from agent_timer import AgentTimer

timer = AgentTimer()

timer.start("llm_call")
# ... call your LLM ...
elapsed = timer.stop("llm_call")
print(f"LLM call: {elapsed:.3f}s")
```

### Context manager

`measure()` starts the timer on entry and stops it on exit — even if the block
raises — so you never leak a running timer:

```python
with timer.measure("llm_call"):
    response = call_my_llm(prompt)

print(f"LLM call: {timer.elapsed('llm_call'):.3f}s")
```

### Lap timers for pipeline steps

```python
timer.start("pipeline")
# ... step 1 ...
timer.lap("pipeline")
# ... step 2 ...
timer.lap("pipeline")
# ... step 3 ...
elapsed = timer.stop("pipeline")

# Each step's duration, including the final step between the last lap() and
# stop(). The durations sum to the total elapsed time.
print(timer.lap_durations("pipeline"))  # [step1_s, step2_s, step3_s]
print(timer.summary())                  # {name: elapsed} for all timers
```

## Methods

| Method | Description |
|--------|-------------|
| `.start(name)` | Start or restart a named timer (chainable) |
| `.stop(name)` | Stop a timer, return elapsed seconds |
| `.measure(name)` | Context manager: start on enter, stop on exit (even on error) |
| `.lap(name)` | Record a lap, return duration since last lap/start |
| `.elapsed(name)` | Current elapsed seconds (running or final) |
| `.state(name)` | Return `TimerState` (IDLE/RUNNING/STOPPED) |
| `.is_running(name)` | True if timer is running |
| `.lap_durations(name)` | List of per-step durations (final step included after `stop`) |
| `.lap_count(name)` | Number of explicit `lap()` calls |
| `.reset(name)` | Reset timer to idle (chainable) |
| `.has(name)` | True if a timer with this name exists |
| `.remove(name)` | Delete a timer (chainable, no-op if absent) |
| `.clear()` | Remove all timers (chainable) |
| `.names()` | Sorted list of timer names |
| `.count()` / `len(timer)` | Number of timers |
| `.summary()` | Dict of `{name: elapsed}` for all timers |

`stop()`, `lap()`, `elapsed()`, and the other read methods raise `KeyError` for
an unknown timer name and `TimerError` for an invalid state transition (e.g.
stopping a timer that is not running).

## Development

Tests use only the standard-library `unittest` module — no third-party test
runner or plugins required:

```bash
python -m unittest discover -s tests
```

## License

MIT

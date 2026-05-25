# agent-timer

Named wall-clock timers for measuring LLM agent step latency. Track how long each step in your agent pipeline takes without external dependencies.

## Install

```bash
pip install agent-timer
```

## Usage

```python
from agent_timer import AgentTimer

timer = AgentTimer()

timer.start("llm_call")
# ... call your LLM ...
elapsed = timer.stop("llm_call")
print(f"LLM call: {elapsed:.3f}s")

# Lap timers for pipeline steps
timer.start("pipeline")
# ... step 1 ...
timer.lap("pipeline")
# ... step 2 ...
timer.lap("pipeline")
elapsed = timer.stop("pipeline")

print(timer.lap_durations("pipeline"))  # [step1_seconds, step2_seconds]
print(timer.summary())                  # all timers
```

## Methods

| Method | Description |
|--------|-------------|
| `.start(name)` | Start or restart a named timer |
| `.stop(name)` | Stop a timer, return elapsed seconds |
| `.lap(name)` | Record a lap, return duration since last lap/start |
| `.elapsed(name)` | Current elapsed seconds (running or final) |
| `.state(name)` | Return `TimerState` (IDLE/RUNNING/STOPPED) |
| `.is_running(name)` | True if timer is running |
| `.lap_durations(name)` | List of durations between laps |
| `.lap_count(name)` | Number of lap calls recorded |
| `.reset(name)` | Reset timer to idle |
| `.remove(name)` | Delete a timer |
| `.clear()` | Remove all timers |
| `.names()` | Sorted list of timer names |
| `.count()` | Number of timers |
| `.summary()` | Dict of `{name: elapsed}` for all timers |

## License

MIT

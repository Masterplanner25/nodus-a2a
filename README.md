# nodus-a2a

**Agent-to-Agent coordination primitives for Nodus AI systems.**

`nodus-a2a` provides the coordination layer between agents: capability-based
routing, load-aware delegation, dead-letter recording, and stuck-run detection.
No external dependencies — stdlib only.

It does not implement the A2A wire protocol (HTTP, Agent Card, tool dispatch);
that is [`nodus-a2a-wire`](https://github.com/Masterplanner25/nodus-a2a-wire).

> **Status:** v0.1.0 — published on [PyPI](https://pypi.org/project/nodus-a2a/).

---

## Install

```bash
pip install nodus-a2a
```

---

## What it provides

| Component | Purpose |
|---|---|
| `AgentRegistry` | Thread-safe registry of agents with capability declarations, health and load |
| `AgentCoordinator` | Decides LOCAL vs DELEGATE execution; selects the lowest-load capable agent |
| `DelegationRequest` / `DelegationResult` | Typed delegation envelopes |
| `DeadLetterService` | Records failed delegations; mark replayed, list and drain |
| `StuckRunWatchdog` | Tracks in-flight runs; fires a callback when a run exceeds its timeout |

---

## Quick start

```python
from nodus_a2a import (
    AgentRegistry, AgentCapabilitySet, AgentHealthStatus,
    AgentCoordinator, DelegationRequest, ExecutionMode,
)

registry = AgentRegistry()
registry.register(AgentCapabilitySet(
    agent_id="memory-agent",
    capabilities=["memory.read", "memory.write"],
    load=0.2,
    health_status=AgentHealthStatus.HEALTHY,
))
registry.register(AgentCapabilitySet(
    agent_id="flow-agent",
    capabilities=["flow.run"],
    load=0.5,
    health_status=AgentHealthStatus.HEALTHY,
))

coordinator = AgentCoordinator(registry, local_agent_id="memory-agent")
req = DelegationRequest(
    operation={"type": "flow.run", "flow": "my-flow"},
    required_capabilities=["flow.run"],
    requesting_agent_id="memory-agent",
    user_id="alice",
)

mode = coordinator.decide_mode(req)
target = coordinator.select_agent(req)
print(mode, target.agent_id)
```

Output:

```
delegate flow-agent
```

`ExecutionMode.LOCAL` and `ExecutionMode.DELEGATE` are the strings `"local"` and
`"delegate"`.

---

## AgentRegistry

```python
agent = AgentCapabilitySet(agent_id="agent-id", capabilities=["cap.a", "cap.b"])
registry.register(agent)                  # register or replace; sets last_seen
registry.update_load("agent-id", 0.7)     # clamped to 0.0-1.0; False if unknown
registry.update_health("agent-id", AgentHealthStatus.DEGRADED)   # False if unknown
registry.get("agent-id")                  # AgentCapabilitySet | None
registry.find_capable(["cap.a", "cap.b"]) # agents with ALL caps, sorted by load, UNAVAILABLE excluded
registry.find_capable(["cap.a"], exclude_degraded=True)   # HEALTHY only
registry.list_all()
print(len(registry), registry.deregister("agent-id"))
```

Output:

```
3 True
```

---

## AgentCoordinator

```python
coordinator = AgentCoordinator(registry, local_agent_id="memory-agent")
mode = coordinator.decide_mode(req)    # "local" or "delegate"
agent = coordinator.select_agent(req)  # AgentCapabilitySet | None (lowest load, never the local agent)
```

`decide_mode()` returns:

- if `local_agent_id` is not in the registry, or is `UNAVAILABLE`: `DELEGATE` when
  another agent can handle the work, `LOCAL` when none can;
- `DELEGATE` if the local agent lacks any required capability;
- `DELEGATE` if another capable agent's load is below 80% of the local agent's;
- `LOCAL` otherwise.

A `DEGRADED` local agent still counts as able to take the work, as in
`find_capable()`; both use `AgentCapabilitySet.can_handle()`. `select_agent()`
returns `None` when no other capable, available agent exists. The `event_bus`
constructor argument is deprecated: it was never used, passing one raises a
`DeprecationWarning`, and it will be removed in a later minor release.

---

## DeadLetterService

```python
from nodus_a2a import DeadLetterService, DelegationResult

dlq = DeadLetterService(on_record=lambda entry: print("dead letter:", entry.result.error))
dlq.record(req, DelegationResult(request_id=req.id, success=False, error="timeout"))
print(len(dlq.list()))           # all entries
print(len(dlq.list(replayed=True)))
print(dlq.mark_replayed(req.id)) # True if found
print(dlq.drain())               # removes all; returns count
```

Output:

```
dead letter: timeout
1
0
True
1
```

Entries live in memory only. If `on_record` raises, the entry is still recorded
and the exception is logged as a warning, with its traceback, on the
`nodus_a2a.deadletter` logger; it is not raised to the caller of `record()`.

---

## StuckRunWatchdog

```python
import logging
from nodus_a2a import StuckRunWatchdog

logger = logging.getLogger("a2a")
watchdog = StuckRunWatchdog(
    timeout_seconds=300,
    check_interval_seconds=30.0,
    on_stuck=lambda run_id: logger.warning("stuck: %s", run_id),
)
watchdog.track("run-abc")
stuck = watchdog.check_once()   # list of stuck IDs; fires on_stuck for each
print(stuck, len(watchdog))
watchdog.complete("run-abc")    # True if it was tracked
```

Output:

```
[] 1
```

`check_once()` is a single scan. `start()` runs it every
`check_interval_seconds` on a daemon thread; `stop()` ends that thread. A stuck
run is reported once: the scan stops tracking it and calls `on_stuck`, so each
tracked run ends exactly once, either `complete()` returns `True` or `on_stuck`
fires. A `complete()` after the report returns `False`. Call `track()` again to
watch a re-dispatched run. Without `on_stuck`, stuck runs are logged as warnings.

---

## Health statuses

| Status | Eligible for delegation? |
|---|---|
| `HEALTHY` | Yes |
| `DEGRADED` | Yes, ranked by load like a healthy agent; excluded by `find_capable(..., exclude_degraded=True)` |
| `UNAVAILABLE` | No — excluded from `find_capable` |

---

## Design

- **No external dependencies.** Five modules; stdlib only (`threading`,
  `dataclasses`, `datetime`, `uuid`, `logging`).
- **Thread-safe.** `AgentRegistry`, `DeadLetterService` and `StuckRunWatchdog`
  use `threading.Lock`.
- **No nodus-lang dependency.** Coordinates agents; does not execute Nodus scripts.

See `docs/design.md` for design decisions.

---

## Development

```bash
pip install -e ".[dev]"
pytest tests/ -q
```

---

## License

MIT — see [LICENSE](LICENSE).

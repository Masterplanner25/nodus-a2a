# Changelog

All notable changes to nodus-a2a are documented here.

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versioning: [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

---

## [0.2.0] — 2026-12-06

**A minor, because two fixes change what callers get.** `decide_mode()` returns
`DELEGATE`, not `LOCAL`, when the local agent is unregistered or `UNAVAILABLE` and
another agent can take the work (#8). `StuckRunWatchdog` reports each stuck run once
and stops tracking it, so `len()` drops and a later `complete()` returns `False` (#10).
Also: `AgentCoordinator(event_bus=...)` is deprecated, since it was never used (#9);
`on_record` failures are logged (#11); `py.typed`, packaging metadata, and CI.

### Added

- **`py.typed`.** The package's annotations are now read by type checkers in projects
  that use it. mypy is clean on the package and runs in CI.

### Changed

- **Packaging metadata.** The license is an SPDX expression (`MIT`) with the license
  file listed; Python 3.11, 3.12 and 3.13 are declared, as CI tests them; keywords,
  `Typing :: Typed` and Changelog/Issues links are added.

### Deprecated

- **#9: `AgentCoordinator(event_bus=...)`.** The argument was stored and never read, so
  a bus passed in never received an event, though the docstring promised
  "coordination events". Passing a bus now raises a `DeprecationWarning`; the
  parameter will be removed in a later minor release. Publish decisions from your own
  code around `decide_mode()`, for example with nodus-events' `EventBus`.

### Fixed

- **#8: `decide_mode()` delegates when the local agent is unregistered or `UNAVAILABLE`
  and another agent can handle the work.** It returned `LOCAL` in both cases, so work
  stayed on an agent the registry itself would not offer, while `select_agent()` named
  a capable one. Whether an agent can take work is now one rule,
  `AgentCapabilitySet.can_handle()`, used by `find_capable()` and `decide_mode()`; a
  `DEGRADED` agent still counts as able. **Not additive:** callers that relied on
  `LOCAL` in those cases now get `DELEGATE`.

- **#10: `StuckRunWatchdog` reports each stuck run once.** `check_once()` left stuck
  runs tracked, so every scan (every 30 s with `start()`) called `on_stuck` for the
  same run again, and a callback that recovers, for example by re-dispatching or
  dead-lettering, re-ran on it indefinitely. The scan now stops tracking a stuck run
  under the lock that selects it, then calls `on_stuck`: each tracked run ends
  exactly once, by `complete()` returning `True` or by `on_stuck`. **Not additive:**
  a reported run no longer counts in `len()`, `complete()` on it returns `False`,
  and code that relied on repeat calls must `track()` the run again.

- **#11: an exception raised by `DeadLetterService`'s `on_record` callback is logged.**
  It was swallowed with no trace, so a persistence callback that failed on every call
  failed silently. It is now logged as a warning with its traceback on the
  `nodus_a2a.deadletter` logger; the entry is still recorded and nothing is raised.
  `on_stuck` failures in `StuckRunWatchdog` now carry their traceback too; both go
  through one helper.

---

## [0.1.0] — 2026-05-30

Initial release of the AgentCoordinator coordination layer.

> **Note:** An earlier iteration of this repo contained an A2A 1.0.0 wire
> protocol adapter (HTTP+JSON/REST server, Agent Card, tool-call dispatch).
> That implementation is maintained and published separately as
> [`nodus-a2a-wire`](https://github.com/Masterplanner25/nodus-a2a-wire)
> (PyPI `nodus-a2a-wire`, module `nodus_a2a_wire`); in this repo's history it is
> commit `10746ce`. (This note used to point at a `v0.0.1-a2a-adapter` tag, which
> was never created.) This release replaces it with the coordination primitives below,
> which have no external dependencies and no nodus-lang requirement.

### Added

- **AgentRegistry** — thread-safe registry of agents keyed by `agent_id`.
  Stores `AgentCapabilitySet` (capabilities list, load 0–1, health status).
  `find_capable(caps)` returns agents sorted by load, excluding `UNAVAILABLE`.
  `update_load`, `update_health`, `deregister`, `get`, `list_all`, `len`.

- **AgentCoordinator** — decides `ExecutionMode.LOCAL` vs `DELEGATE` for a
  `DelegationRequest`. Selects the lowest-load capable agent via `select_agent`.

- **DelegationRequest / DelegationResult** — typed delegation envelopes.
  `DelegationRequest` carries `operation`, `required_capabilities`,
  `requesting_agent_id`, `user_id`, and a UUID `id`. `DelegationResult`
  carries `success`, optional `result` / `error`, and `target_agent`.

- **DeadLetterService** — records failed `DelegationResult`s with their
  originating request. `list(replayed?)`, `mark_replayed(id)`, `drain()`,
  optional `on_record` callback, `len`.

- **StuckRunWatchdog** — tracks in-flight runs by ID; `check_once()` returns
  run IDs that have exceeded `timeout_seconds` and fires the `on_stuck`
  callback for each. `start()`/`stop()` run the check on a background thread.

- **23 tests** in `tests/test_a2a.py` covering all five components.

- **No external dependencies** — stdlib only (`threading`, `dataclasses`,
  `datetime`, `uuid`, `logging`).

[0.2.0]: https://github.com/Masterplanner25/nodus-a2a/releases/tag/v0.2.0
[0.1.0]: https://pypi.org/project/nodus-a2a/0.1.0/

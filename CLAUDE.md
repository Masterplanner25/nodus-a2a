# nodus-a2a — Claude instructions

## What this is, and where it sits

The **AgentCoordinator** coordination layer: `AgentRegistry`, `AgentCoordinator`
(LOCAL vs DELEGATE), `DelegationRequest`/`DelegationResult`, `DeadLetterService`,
`StuckRunWatchdog`. Stdlib only, no runtime dependencies. Published to **PyPI** as
`nodus-a2a`, module `nodus_a2a`.

How it relates to Nodus (the language lives at `C:\dev\Coding Language`, repo
`Masterplanner25/Nodus`):

- It does **not** depend on `nodus-lang` and imports nothing from it
  (`docs/design.md` D2). It is therefore **not a registered dependent**: nodus-lang's
  Gate 10a does not run this suite. It is tracked by the language repo's
  `tools/check_publish_drift.py`.
- No other companion depends on it, and it depends on none.
- **This is not the A2A wire-protocol adapter.** That code (`A2AHttpServer`,
  Agent Card, tool dispatch) lived in this repo until commit `10746ce`, was replaced
  by the coordinator, and is now published separately as `nodus-a2a-wire` (module
  `nodus_a2a_wire`) from `C:\dev\a2a-wire-pub`. The full story is in the language
  repo, `docs/ecosystem/COMPANION_REPOS.md` § nodus-a2a.

## Running and testing

```powershell
cd C:\dev\nodus-a2a
"C:/dev/Coding Language/.venv/Scripts/python.exe" -m pytest -q
& "C:/dev/Coding Language/.venv/Scripts/python.exe" -m ruff check .
```

The language repo's `.venv` has this package installed editable. All tests are in
`tests/test_a2a.py`.

**CI** (`.github/workflows/ci.yml`, one job named `test`) runs on every push and PR:
ruff 0.17.6 (rule set stated in `pyproject.toml`), mypy, pytest on 3.11, 3.12 and 3.13,
a build plus `twine check`, and a smoke test of the installed wheel: it declares no
dependency, every `__all__` name imports from it, and the README's Quick start runs and
prints exactly the README's `Output:` block. Change one and the other in the same PR.
`test` is the required status check on `main`; rename the job and the protection rule
must change with it.

## Rules

- **Keep the package stdlib-only.** That is the design (D1) and the reason it carries
  no nodus-lang range to keep in step.
- **Never ship a module named `nodus_a2a` from anywhere else.** The wire adapter used
  to, and installing it over this package deleted `AgentCoordinator`,
  `AgentRegistry` and `DeadLetterService` with pip reporting success (NAME-COL-001).
  Renaming a distribution does not rename its module.
- **Issues filed here about the wire adapter belong in nodus-a2a-wire**
  (`C:\dev\a2a-wire-pub`). #1 and #2 were; they were transferred there (its #4 and #5)
  and closed. Transfer, rather than fix here, anything about `A2AHttpServer`, Agent
  Cards or tool dispatch.
- `.gitignore` ignores `src/`, where the old adapter lived. Nothing in this package
  belongs there.
- Old pre-split commits carry an `@ ` subject prefix; that is history, not a convention.

## Version: one place

`pyproject.toml` (`version =`). There is no `__version__` and no test pins the
version. `README.md` and `llms.txt` state it in prose.

## Release

0.1.0 has no tag or GitHub release; 0.2.0 is the first with both (`v0.2.0`).

1. `CHANGELOG.md` `[Unreleased]` → `[X.Y.Z] — date`; bump `pyproject.toml`.
2. Run the suite. PR to `main` and merge it.
3. From a clean tree (a `git worktree add --detach` of the merge commit), clear `dist/`, then
   `python -m build` → `python -m twine check dist/*`.
4. `python -m twine upload dist/nodus_a2a-X.Y.Z*` (account-scoped token in
   `~/.pypirc`). **Never write a token into any file in any repo.**
5. Tag `vX.Y.Z` and create the GitHub release **only after** the upload succeeds.
6. `pip install nodus-a2a==X.Y.Z` in a fresh venv to confirm. PyPI's JSON API and
   simple index lag for minutes after an upload; that is not a failed upload.

## Repo mechanics

- **Default branch is `main`**, protected: a PR, the `test` check passing on an up-to-date
  branch, admins included; no force-push or deletion. Branches delete on merge. Branch,
  PR, the user merges.
- **The package ships `py.typed`**: keep mypy clean, since consumers' type checkers read
  these annotations.
- Commit with the `Co-Authored-By: Claude <model you are running> <noreply@anthropic.com>`
  trailer.
- A commit or PR body with `fix`/`close`/`resolve` before `#N` closes issue N on merge,
  even after "not". Only use them for issues the change resolves.
- `CHANGELOG.md` entries go in `[Unreleased]` in the same PR as the change.
- `Session Handoff Summary.md` at the root is gitignored: local notes on where work
  stopped, never committed.

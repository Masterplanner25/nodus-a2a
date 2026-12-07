# Contributing to nodus-a2a

## Setup

```bash
git clone https://github.com/Masterplanner25/nodus-a2a.git
cd nodus-a2a
pip install -e ".[dev]"
```

## Running tests

```bash
pytest tests/ -q
```

## Lint and types

```bash
pip install ruff==0.17.6 mypy
ruff check .                             # rule set stated in pyproject.toml
mypy nodus_a2a --ignore-missing-imports  # the package ships py.typed
```

## Code style

- Python 3.11+ (CI runs 3.11, 3.12 and 3.13)
- No external dependencies in the main package (stdlib only)
- Type hints on all public functions
- Tests live in `tests/test_a2a.py`

## Submitting changes

`main` is protected: every change, the maintainer's included, goes through a pull
request, and nothing merges until the `test` check passes on a branch up to date with
`main`.

1. Create a branch from `main` (or from a fork).
2. Add tests for any new behaviour.
3. Add an entry under `[Unreleased]` in `CHANGELOG.md` in the same pull request, for
   any change a user could notice. Reference the issue number.
4. Run the tests, ruff and mypy. If you change the README's Quick start, keep its
   `Output:` block exact: CI runs the example against the built wheel and compares.
5. Open a pull request saying what changes and why. CI (`.github/workflows/ci.yml`)
   runs ruff, mypy, the tests on Python 3.11, 3.12 and 3.13, a build with
   `twine check`, and a smoke test of the installed wheel.

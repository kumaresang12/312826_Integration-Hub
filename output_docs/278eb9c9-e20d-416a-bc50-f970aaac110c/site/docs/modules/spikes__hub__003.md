# Module — `spikes/HUB-003`

_Domain hint: `Journey manifest schema validation and compilation (spike/prototype)`_

## Responsibility

Contains the HUB-003 spike, a proof-of-concept validating the Journey Manifest Schema and a minimal compiler. It defines Python dependencies (`jsonschema`, `pydantic`) and provides a `run_tests.py` entry point that orchestrates validation, compilation, and negative-case test suites from the `tests` module, reporting overall spike results.

## Public surface

- `main`
- `run_tests.py`

## Collaborators

- `tests`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/.gitignore` | This is a Git configuration file that specifies patterns for files and directories that should be… | — |
| `spikes/HUB-003/README.md` | This README documents the HUB-003 spike, which validates the Journey Manifest Schema & Minimal Co… | — |
| `spikes/HUB-003/requirements.txt` | This is a Python requirements file that specifies project dependencies. It declares that the proj… | — |
| `spikes/HUB-003/run_tests.py` | This file serves as the main test runner for the HUB-003 spike. It orchestrates the execution of… | `main` |

---

See also: [Modules index](index.md) — every module in this run.

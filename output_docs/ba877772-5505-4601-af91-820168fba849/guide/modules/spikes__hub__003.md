# Module — `spikes/HUB-003`

_Domain hint: `Workflow orchestration / journey manifest compilation for Temporal`_

## Responsibility

Hosts the HUB-003 spike, a proof-of-concept for defining and compiling journey manifest schemas targeted at Temporal workflows. Provides documentation of the manifest format and compiler, declares Python dependencies (`jsonschema`, `pydantic`), and offers a top-level `run_tests.py` entry point that orchestrates validation, compilation, and negative-case test suites from the `tests` module.

## Public surface

- `main`
- `run_tests.py`

## Collaborators

- `tests`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/.gitignore` | Configures Git to ignore Python build artifacts, environment directories, IDE files, and other ge… | — |
| `spikes/HUB-003/README.md` | This README documents the HUB-003 proof-of-concept, which defines journey manifest schemas for Te… | — |
| `spikes/HUB-003/requirements.txt` | Specifies Python package dependencies for the HUB-003 spike, including jsonschema and pydantic li… | — |
| `spikes/HUB-003/run_tests.py` | This file serves as a test runner script that orchestrates and executes all test suites for the H… | `main` |

---

See also: [Modules index](index.md) — every module in this run.

# Module — `spikes/HUB-003`

_Domain hint: `Journey manifest compilation and Temporal workflow orchestration (proof-of-concept spike)`_

## Responsibility

Contains the HUB-003 spike/POC that validates journey manifest schema design, compilation, and Temporal workflow execution. Provides a top-level test runner (`run_tests.py`) that orchestrates validation, compilation, and negative-case test suites from the `tests` module, along with project documentation, dependency specifications, and Git ignore rules for the spike environment.

## Public surface

- `main`

## Collaborators

- `tests`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/.gitignore` | Specifies patterns for files and directories that Git should ignore in the HUB-003 spike project,… | — |
| `spikes/HUB-003/README.md` | Documents the HUB-003 POC validation, providing a comprehensive overview of journey manifest sche… | — |
| `spikes/HUB-003/requirements.txt` | This file specifies the Python package dependencies required for the HUB-003 spike project. It li… | — |
| `spikes/HUB-003/run_tests.py` | This file serves as a test runner that executes all compiler test suites in sequence (validation,… | `main` |

---

See also: [Modules index](index.md) — every module in this run.

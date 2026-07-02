# Module — `spikes/HUB-003`

_Domain hint: `Compiler/schema validation spike (proof-of-concept research)`_

## Responsibility

Contains the HUB-003 spike project — a proof-of-concept exploring compiler validation, compilation, and negative test scenarios. Provides project scaffolding (gitignore, README documenting POC results and acceptance criteria, `requirements.txt` pinning `jsonschema` and `pydantic`) and a top-level `run_tests.py` script that orchestrates the full test suite by invoking test modules from `tests` (validation, compilation, negative cases) and reporting aggregate pass/fail status.

## Public surface

- `run_tests.py:main`

## Collaborators

- `tests`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/.gitignore` | Specifies files and directories to be ignored by Git version control for the HUB-003 spike projec… | — |
| `spikes/HUB-003/README.md` | Documents the HUB-003 spike, providing a summary of POC validation results, experiment findings,… | — |
| `spikes/HUB-003/requirements.txt` | Specifies Python package dependencies required for the project, including jsonschema for JSON sch… | — |
| `spikes/HUB-003/run_tests.py` | This file is a test runner script that executes all compiler test suites (validation, compilation… | `main` |

---

See also: [Modules index](index.md) — every module in this run.

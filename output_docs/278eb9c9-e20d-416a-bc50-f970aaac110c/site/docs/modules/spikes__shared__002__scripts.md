# Module — `spikes/SHARED-002/scripts`

_Domain hint: `developer tooling / local environment bootstrap`_

## Responsibility

Provides cross-platform convenience scripts (PowerShell for Windows and Bash for Unix-like systems) to bootstrap the SHARED-002 spike's local development stack via `docker compose`, handling directory navigation to the project root and emitting user-facing status messages. The module is isolated with no code-level dependencies on other modules in the graph.

## Public surface

- `run_local.ps1`
- `run_local.sh`

## Collaborators

- `docker compose`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/scripts/run_local.ps1` | PowerShell script that navigates to the project root directory and starts the local development s… | — |
| `spikes/SHARED-002/scripts/run_local.sh` | Shell script that navigates to the project directory and launches the local development stack usi… | — |

---

See also: [Modules index](index.md) — every module in this run.

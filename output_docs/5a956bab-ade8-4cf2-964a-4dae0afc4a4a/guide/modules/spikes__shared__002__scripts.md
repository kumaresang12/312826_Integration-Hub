# Module — `spikes/SHARED-002/scripts`

_Domain hint: `Developer tooling / local environment bootstrap`_

## Responsibility

Provides cross-platform developer convenience scripts (PowerShell for Windows, Bash for Unix-like systems) that bootstrap the local development environment for the SHARED-002 spike by changing to the project root and invoking `docker-compose up --build -d` to build and start services in detached mode. This module is isolated in the dependency graph, serving purely as an operational entry point rather than as an importable code dependency.

## Public surface

- `run_local.ps1`
- `run_local.sh`

## Collaborators

- `docker-compose (external tooling)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/scripts/run_local.ps1` | PowerShell script that navigates to the project root directory and launches the local development… | — |
| `spikes/SHARED-002/scripts/run_local.sh` | This shell script automates the startup of the local development environment by navigating to the… | — |

---

See also: [Modules index](index.md) — every module in this run.

# Module — `spikes/SHARED-002/scripts`

_Domain hint: `developer tooling / local environment bootstrap`_

## Responsibility

Provides cross-platform convenience scripts (PowerShell and Bash variants) to launch the local development environment for the SHARED-002 spike by invoking `docker compose` from the project root. This module is an isolated tooling helper with no code-level dependencies on other modules in the repository.

## Public surface

- `run_local.ps1`
- `run_local.sh`

## Collaborators

- `docker`
- `docker-compose`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/scripts/run_local.ps1` | PowerShell script that starts the local development environment by navigating to the project root… | — |
| `spikes/SHARED-002/scripts/run_local.sh` | This bash script provides a convenience wrapper to start the local development environment. It na… | — |

---

See also: [Modules index](index.md) — every module in this run.

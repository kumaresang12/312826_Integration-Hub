# Module — `spikes/SHARED-002/scripts`

_Domain hint: `developer tooling / local environment orchestration`_

## Responsibility

Provides cross-platform launcher scripts (PowerShell and Bash) that bootstrap the local development environment for the SHARED-002 spike by invoking `docker compose up --build -d` from the project root. The module is isolated in the dependency graph and serves purely as an operator-facing entry point for spinning up the Dockerized dev stack.

## Public surface

- `run_local.ps1`
- `run_local.sh`

## Collaborators

- `docker-compose.yml (project root)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/scripts/run_local.ps1` | PowerShell script that automates starting the local development environment by navigating to the… | — |
| `spikes/SHARED-002/scripts/run_local.sh` | A bash script that builds and starts the local development Docker stack in detached mode. It navi… | — |

---

See also: [Modules index](index.md) — every module in this run.

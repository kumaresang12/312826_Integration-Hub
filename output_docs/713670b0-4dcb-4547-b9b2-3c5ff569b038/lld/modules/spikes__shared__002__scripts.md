# Module — `spikes/SHARED-002/scripts` (LLD)

The `spikes/SHARED-002/scripts` module exists solely to provide operator-facing entry points for the SHARED-002 spike's local development environment. Its public surface consists of two launcher scripts — `run_local.ps1` and `run_local.sh` — that wrap a single `docker compose up --build -d` invocation against the project-root `docker-compose.yml`. With zero fan-in and zero fan-out, the module is a true leaf in the dependency graph: no other module depends on it, and it depends on no application code, only the Docker Compose manifest at the repository boundary.

This isolation is deliberate. Both scripts navigate to the project root, invoke the same Docker command, and exit; they carry no business logic and expose no symbols to the rest of the system. The dual-platform implementation (PowerShell for Windows, Bash for Unix-like systems) removes friction for developers working across different operating systems, but the scripts themselves remain structurally identical.

For the two files inside this module and their individual purposes, consult the Codebase Guide entry for `spikes/SHARED-002/scripts`.

_Domain hint: `developer tooling / local environment orchestration`_

## Responsibility

Provides cross-platform launcher scripts (PowerShell and Bash) that bootstrap the local development environment for the SHARED-002 spike by invoking `docker compose up --build -d` from the project root. The module is isolated in the dependency graph and serves purely as an operator-facing entry point for spinning up the Dockerized dev stack.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 2 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `run_local.ps1`
- `run_local.sh`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/scripts/run_local.ps1` | PowerShell script that automates starting the local development environment by navigating to the… | — |
| `spikes/SHARED-002/scripts/run_local.sh` | A bash script that builds and starts the local development Docker stack in detached mode. It navi… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002__scripts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

# Module — `spikes/SHARED-002/scripts`

_Domain hint: `Developer tooling / local environment orchestration`_

## Responsibility

Provides cross-platform convenience scripts (`run_local.ps1` for Windows PowerShell and `run_local.sh` for Unix shells) that bootstrap the SHARED-002 spike's local development environment by navigating to the project root and invoking `docker compose up --build` to build and start the containerized stack. The module is isolated in the dependency graph, serving purely as developer-facing tooling with no code-level consumers.

## Public surface

- `run_local.ps1`
- `run_local.sh`

## Collaborators

- `docker compose`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/scripts/run_local.ps1` | PowerShell script that orchestrates the local development environment by changing to the project'… | — |
| `spikes/SHARED-002/scripts/run_local.sh` | Shell script that starts the local development environment by navigating to the project directory… | — |

---

See also: [Modules index](index.md) — every module in this run.

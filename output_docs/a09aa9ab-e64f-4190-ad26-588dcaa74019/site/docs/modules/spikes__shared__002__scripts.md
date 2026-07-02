# Module — `spikes/SHARED-002/scripts`

_Domain hint: `developer tooling / local environment bootstrap`_

## Responsibility

Provides cross-platform developer convenience scripts for launching the SHARED-002 spike's local development environment via Docker Compose. Contains equivalent PowerShell (`run_local.ps1`) and Bash (`run_local.sh`) entrypoints that change into the project directory and bring up the containerized stack. This module is isolated with no code-level dependencies on other modules in the repository.

## Public surface

- `run_local.ps1`
- `run_local.sh`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/scripts/run_local.ps1` | PowerShell script that sets up and launches the local development environment by changing to the… | — |
| `spikes/SHARED-002/scripts/run_local.sh` | A bash script that sets up and runs the local development environment by navigating to the projec… | — |

---

See also: [Modules index](index.md) — every module in this run.

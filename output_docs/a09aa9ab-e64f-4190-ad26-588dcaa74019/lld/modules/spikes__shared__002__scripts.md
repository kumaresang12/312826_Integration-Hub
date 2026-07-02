# Module — `spikes/SHARED-002/scripts` (LLD)

The `spikes/SHARED-002/scripts` module provides cross-platform convenience entrypoints for launching the SHARED-002 spike's local development environment, shipping equivalent PowerShell and Bash implementations (`run_local.ps1` and `run_local.sh`) that navigate to the project directory and invoke Docker Compose. This is a pure leaf module with fan-in and fan-out both at zero: it depends on no other repository modules and no repository modules depend on it. The scripts live outside the normal module dependency graph, which is appropriate for developer tooling that wraps external orchestration (Docker Compose) rather than participating in application logic.

The public surface consists solely of the two shell scripts themselves; there are no exported symbols, classes, or libraries to integrate against. Both scripts perform identical operations in their respective shell dialects, reducing friction for developers on Windows (PowerShell) and Unix-like systems (Bash). This symmetry ensures the local bootstrap experience is consistent regardless of host OS, a common pattern when a polyglot team needs to spin up containerized infrastructure without requiring everyone to adopt a single scripting runtime.

For a complete file listing and per-file purpose statements, consult the Codebase Guide entry for `spikes/SHARED-002/scripts`, which enumerates both shell scripts and their respective platform coverage.

_Domain hint: `developer tooling / local environment bootstrap`_

## Responsibility

Provides cross-platform developer convenience scripts for launching the SHARED-002 spike's local development environment via Docker Compose. Contains equivalent PowerShell (`run_local.ps1`) and Bash (`run_local.sh`) entrypoints that change into the project directory and bring up the containerized stack. This module is isolated with no code-level dependencies on other modules in the repository.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 2 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `run_local.ps1`
- `run_local.sh`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/scripts/run_local.ps1` | PowerShell script that sets up and launches the local development environment by changing to the… | — |
| `spikes/SHARED-002/scripts/run_local.sh` | A bash script that sets up and runs the local development environment by navigating to the projec… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002__scripts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

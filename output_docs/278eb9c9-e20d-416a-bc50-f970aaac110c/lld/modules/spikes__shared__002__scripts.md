# Module — `spikes/SHARED-002/scripts` (LLD)

The `spikes/SHARED-002/scripts` module carries responsibility for bootstrapping the SHARED-002 spike's local development environment through cross-platform convenience wrappers around `docker compose`. With a fan-in of zero and fan-out of zero, this is a pure leaf module with no code-level dependencies on or from other modules in the system—its sole collaborator is the external `docker compose` CLI. The public surface consists of `run_local.ps1` and `run_local.sh`, offering functionally equivalent entry points for Windows and Unix-like environments respectively; both navigate to the project root before invoking the compose stack and emitting status messages to the developer.

This isolation is by design: developer tooling that orchestrates external processes benefits from minimal coupling to application code, allowing engineers to run the stack without navigating dependency graphs or understanding internal module boundaries. The dual-script approach addresses platform heterogeneity at the entry point rather than inside shared logic, trading a small amount of duplication for immediate executability on both PowerShell and Bash runtimes. Because the module has no dependents, changes to script behavior (argument parsing, error handling, compose profiles) remain locally scoped and present no risk of cascading refactors.

For the complete file listing and per-file purpose annotations, consult the Codebase Guide entry for `spikes/SHARED-002/scripts`.

_Domain hint: `developer tooling / local environment bootstrap`_

## Responsibility

Provides cross-platform convenience scripts (PowerShell for Windows and Bash for Unix-like systems) to bootstrap the SHARED-002 spike's local development stack via `docker compose`, handling directory navigation to the project root and emitting user-facing status messages. The module is isolated with no code-level dependencies on other modules in the graph.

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
| `spikes/SHARED-002/scripts/run_local.ps1` | PowerShell script that navigates to the project root directory and starts the local development s… | — |
| `spikes/SHARED-002/scripts/run_local.sh` | Shell script that navigates to the project directory and launches the local development stack usi… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002__scripts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

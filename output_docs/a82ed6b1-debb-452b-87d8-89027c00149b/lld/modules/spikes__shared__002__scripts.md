# Module — `spikes/SHARED-002/scripts` (LLD)

The `spikes/SHARED-002/scripts` module serves as an isolated developer tooling layer, providing cross-platform convenience wrappers (`run_local.ps1` and `run_local.sh`) that launch the local development environment by invoking `docker compose` from the project root. Both scripts are functionally equivalent, offering PowerShell and Bash variants to accommodate different shell preferences on Windows and Unix-like systems. The module carries no code-level dependencies within the repository—fan-in and fan-out are both zero—making it a pure leaf in the dependency graph, coupled only to external runtime dependencies `docker` and `docker-compose`.

The public surface consists solely of the two launch scripts, which exist to reduce friction during local environment bootstrap rather than to expose reusable logic or abstractions. No other modules depend on this tooling, reinforcing its role as a spike-scoped utility rather than a shared service. The absence of degraded files and the minimal scope suggest this module was purpose-built for the SHARED-002 spike and is unlikely to be promoted into broader infrastructure.

For a complete file listing and individual file purposes, consult the Codebase Guide entry for `spikes/SHARED-002/scripts`.

_Domain hint: `developer tooling / local environment bootstrap`_

## Responsibility

Provides cross-platform convenience scripts (PowerShell and Bash variants) to launch the local development environment for the SHARED-002 spike by invoking `docker compose` from the project root. This module is an isolated tooling helper with no code-level dependencies on other modules in the repository.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 2 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `run_local.ps1`
- `run_local.sh`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/scripts/run_local.ps1` | PowerShell script that starts the local development environment by navigating to the project root… | — |
| `spikes/SHARED-002/scripts/run_local.sh` | This bash script provides a convenience wrapper to start the local development environment. It na… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002__scripts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

# Module — `spikes/SHARED-002/scripts` (LLD)

The `spikes/SHARED-002/scripts` module provides cross-platform developer convenience scripts that bootstrap the local development environment for the SHARED-002 spike, exposing `run_local.ps1` for Windows (PowerShell) and `run_local.sh` for Unix-like systems. Both scripts navigate to the project root and invoke `docker-compose up --build -d` to build and start services in detached mode, delegating all container orchestration to the external Docker Compose tooling. The public surface consists solely of these two shell entry points; no code symbols are exported for import.

With zero fan-in and zero fan-out, this module is a leaf node isolated from the dependency graph—no other modules depend on it, and it imports no application code. Its coupling is entirely operational: developers run these scripts manually from their terminals to stand up the environment, rather than importing functions or classes into a build pipeline. This isolation is deliberate, keeping environment-bootstrap logic decoupled from the codebase's runtime modules and ensuring the spike remains self-contained.

For a complete listing of files and deeper operational context, consult the Codebase Guide entry for `spikes/SHARED-002/scripts`.

_Domain hint: `Developer tooling / local environment bootstrap`_

## Responsibility

Provides cross-platform developer convenience scripts (PowerShell for Windows, Bash for Unix-like systems) that bootstrap the local development environment for the SHARED-002 spike by changing to the project root and invoking `docker-compose up --build -d` to build and start services in detached mode. This module is isolated in the dependency graph, serving purely as an operational entry point rather than as an importable code dependency.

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
| `spikes/SHARED-002/scripts/run_local.ps1` | PowerShell script that navigates to the project root directory and launches the local development… | — |
| `spikes/SHARED-002/scripts/run_local.sh` | This shell script automates the startup of the local development environment by navigating to the… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002__scripts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

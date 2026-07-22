# Module — `spikes/SHARED-002/scripts` (LLD)

The `spikes/SHARED-002/scripts` module provides cross-platform convenience wrappers for spinning up the local development environment, exposing `run_local.ps1` and `run_local.sh` to cover Windows PowerShell and Unix shell contexts respectively. Both scripts navigate to the project directory root and delegate to `docker compose up --build`, ensuring developers on any platform can bootstrap the containerized stack with a single invocation. Fan-in and fan-out are both zero—this is a leaf module with no code-level dependents and no imports from other modules in the codebase, making it purely a developer experience surface rather than a programmatic dependency.

The public surface consists solely of the two shell scripts; there are no exported symbols or libraries that other modules consume. The single collaborator is the external `docker compose` CLI, which the scripts shell out to. This isolation is typical for environment orchestration tooling: the module sits at the boundary between developer workflow and the containerized runtime, with no coupling to application logic or internal libraries. Because it has no dependents, changes to script invocation or container startup sequencing remain local and carry no risk of cascading breaks.

For a complete file listing and individual file-level design notes, see the Codebase Guide entry for `spikes/SHARED-002/scripts`.

_Domain hint: `Developer tooling / local environment orchestration`_

## Responsibility

Provides cross-platform convenience scripts (`run_local.ps1` for Windows PowerShell and `run_local.sh` for Unix shells) that bootstrap the SHARED-002 spike's local development environment by navigating to the project root and invoking `docker compose up --build` to build and start the containerized stack. The module is isolated in the dependency graph, serving purely as developer-facing tooling with no code-level consumers.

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
| `spikes/SHARED-002/scripts/run_local.ps1` | PowerShell script that orchestrates the local development environment by changing to the project'… | — |
| `spikes/SHARED-002/scripts/run_local.sh` | Shell script that starts the local development environment by navigating to the project directory… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002__scripts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

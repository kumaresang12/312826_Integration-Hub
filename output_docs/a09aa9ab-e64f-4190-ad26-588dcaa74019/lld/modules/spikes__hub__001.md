# Module — `spikes/HUB-001` (LLD)

The `spikes/HUB-001` directory carries responsibility for validating Temporal cluster deployment and multi-tenancy patterns through a self-contained proof-of-concept environment. It orchestrates a local stack via `docker-compose-temporal.yaml`, which spins up the Temporal server, PostgreSQL persistence, the Temporal UI, and three worker containers—`tenant-worker-1`, `tenant-worker-2`, and `journey-execution-worker`—each isolated to demonstrate namespace-based tenancy. The PowerShell script `register-namespaces.ps1` provisions the three namespaces (`tenant-acme`, `tenant-contoso`, and a journey-execution namespace) against the running cluster, completing the multi-tenant topology that the spike was chartered to explore.

This module exhibits zero fan-in and zero fan-out, confirming it exists outside the main code graph as a research artifact. Its public surface enumerates the Docker Compose service names and tenant namespaces rather than exported symbols, reflecting its infrastructure-as-code nature. The `README.md` and `IMPLEMENTATION_VERIFICATION.md` files capture acceptance criteria and evidence for stakeholders reviewing the spike's findings. External collaborators—`temporalio/auto-setup`, `temporalio/ui`, `postgres`, `kubectl`, and `tctl`—are orchestration and tooling dependencies, not runtime code modules, underscoring that HUB-001 is a standalone environment rather than a library or service component.

For the complete file inventory and individual file purposes within this spike, consult the **Codebase Guide** entry for `spikes/HUB-001`.

_Domain hint: `Workflow orchestration infrastructure / multi-tenant Temporal cluster spike`_

## Responsibility

Provides the HUB-001 spike environment for validating Temporal Cluster Deployment & Multi-Tenancy. It bundles a local Docker Compose stack (Temporal server, UI, PostgreSQL, and per-tenant workers) alongside a PowerShell script to register tenant namespaces, plus README and verification documentation that record acceptance-criteria evidence. This module is isolated (no code-graph fan-in/out) and functions as a standalone research/proof-of-concept artifact rather than a runtime dependency of other modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 13 symbol(s) |
| Collaborators | 5 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `docker-compose-temporal.yaml`
- `register-namespaces.ps1`
- `README.md`
- `IMPLEMENTATION_VERIFICATION.md`
- `temporal`
- `temporal-ui`
- `temporal-postgresql`
- `tenant-worker-1`
- `tenant-worker-2`
- `journey-execution-worker`
- `tenant-acme`
- `tenant-contoso`
- `tenant-default`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/.gitignore` | This .gitignore file specifies patterns for files and directories that should be excluded from ve… | — |
| `spikes/HUB-001/IMPLEMENTATION_VERIFICATION.md` | This markdown document serves as a verification record for the HUB-001 spike, confirming that all… | — |
| `spikes/HUB-001/README.md` | Documentation file for spike HUB-001 that describes the experiment setup, story context, research… | `setup instructions`, `verification procedures`, `architecture overview`, … (+1) |
| `spikes/HUB-001/docker-compose-temporal.yaml` | Defines a Docker Compose configuration for deploying a local Temporal workflow orchestration envi… | `temporal`, `temporal-ui`, `temporal-postgresql`, … (+3) |
| `spikes/HUB-001/register-namespaces.ps1` | PowerShell script that registers three Temporal tenant namespaces (tenant-acme, tenant-contoso, t… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

# Module — `spikes/HUB-001`

_Domain hint: `Workflow orchestration infrastructure / multi-tenant Temporal cluster spike`_

## Responsibility

Provides the HUB-001 spike environment for validating Temporal Cluster Deployment & Multi-Tenancy. It bundles a local Docker Compose stack (Temporal server, UI, PostgreSQL, and per-tenant workers) alongside a PowerShell script to register tenant namespaces, plus README and verification documentation that record acceptance-criteria evidence. This module is isolated (no code-graph fan-in/out) and functions as a standalone research/proof-of-concept artifact rather than a runtime dependency of other modules.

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

## Collaborators

- `temporalio/auto-setup`
- `temporalio/ui`
- `postgres`
- `kubectl`
- `tctl`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/.gitignore` | This .gitignore file specifies patterns for files and directories that should be excluded from ve… | — |
| `spikes/HUB-001/IMPLEMENTATION_VERIFICATION.md` | This markdown document serves as a verification record for the HUB-001 spike, confirming that all… | — |
| `spikes/HUB-001/README.md` | Documentation file for spike HUB-001 that describes the experiment setup, story context, research… | `setup instructions`, `verification procedures`, `architecture overview`, … (+1) |
| `spikes/HUB-001/docker-compose-temporal.yaml` | Defines a Docker Compose configuration for deploying a local Temporal workflow orchestration envi… | `temporal`, `temporal-ui`, `temporal-postgresql`, … (+3) |
| `spikes/HUB-001/register-namespaces.ps1` | PowerShell script that registers three Temporal tenant namespaces (tenant-acme, tenant-contoso, t… | — |

---

See also: [Modules index](index.md) — every module in this run.

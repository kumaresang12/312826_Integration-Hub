# Module — `spikes/HUB-001`

_Domain hint: `Temporal workflow orchestration cluster deployment and tenant namespace isolation (infrastructure spike)`_

## Responsibility

Isolated spike (HUB-001) that validates Temporal's viability as the durable workflow engine for the platform, focusing on cluster deployment and multi-tenancy. It bundles a `docker-compose-temporal.yaml` local stack (Temporal server, admin-tools, UI, PostgreSQL, and three tenant workers), a PowerShell script `register-namespaces.ps1` for provisioning per-tenant namespaces via `tctl`/`kubectl`, and documentation (`README.md`, `IMPLEMENTATION_VERIFICATION.md`) covering deployment, verification steps, and acceptance-criteria evidence. It is a standalone module with no code fan-in/fan-out — its outputs are deployment artifacts and verified patterns to be adopted elsewhere.

## Public surface

- `docker-compose-temporal.yaml`
- `register-namespaces.ps1`
- `README.md`
- `IMPLEMENTATION_VERIFICATION.md`

## Collaborators

- `temporalio/auto-setup`
- `temporalio/admin-tools`
- `temporalio/ui`
- `postgres`
- `kubectl`
- `tctl`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/.gitignore` | This is a .gitignore file that specifies which files and directories should be excluded from vers… | — |
| `spikes/HUB-001/IMPLEMENTATION_VERIFICATION.md` | This markdown document verifies the implementation status of HUB-001 (Temporal Cluster Deployment… | `implementation_status_report`, `verification_commands`, `resource_requirements_documentation` |
| `spikes/HUB-001/README.md` | This README file documents the HUB-001 experiment, which validates Temporal's durability and mult… | `deployment_instructions`, `test_commands`, `verification_procedures` |
| `spikes/HUB-001/docker-compose-temporal.yaml` | Defines a Docker Compose configuration for orchestrating a complete Temporal workflow environment… | `temporal`, `temporal-admin-tools`, `temporal-ui`, … (+4) |
| `spikes/HUB-001/register-namespaces.ps1` | PowerShell script that registers Temporal tenant namespaces by executing tctl commands via kubect… | — |

---

See also: [Modules index](index.md) — every module in this run.

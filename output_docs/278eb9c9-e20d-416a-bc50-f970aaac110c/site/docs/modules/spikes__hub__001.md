# Module — `spikes/HUB-001`

_Domain hint: `Temporal workflow orchestration infrastructure and multi-tenant deployment spike`_

## Responsibility

Provides the local deployment and verification harness for spike HUB-001 (Temporal Cluster Deployment & Multi-Tenancy). Contains Docker Compose infrastructure for a Temporal stack (server, PostgreSQL, UI, and per-tenant workers for `acme`, `contoso`, `default`, and `journey`), a PowerShell script to register tenant namespaces via `kubectl` and `tctl`, and documentation covering setup, end-to-end run instructions, and acceptance-criteria verification. This module is isolated in the dependency graph — it stands alone as an operational spike environment rather than being imported by other modules.

## Public surface

- `docker-compose-temporal.yaml`
- `register-namespaces.ps1`
- `README.md`
- `IMPLEMENTATION_VERIFICATION.md`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/.gitignore` | Specifies files and directories to be ignored by Git version control for the HUB-001 spike projec… | — |
| `spikes/HUB-001/IMPLEMENTATION_VERIFICATION.md` | Documents the implementation verification and acceptance criteria status for HUB-001 (Temporal Cl… | — |
| `spikes/HUB-001/README.md` | This README file documents the HUB-001 spike, providing comprehensive setup instructions, deploym… | — |
| `spikes/HUB-001/docker-compose-temporal.yaml` | Defines a Docker Compose configuration for running a complete Temporal workflow orchestration sta… | — |
| `spikes/HUB-001/register-namespaces.ps1` | PowerShell script that automates the registration of Temporal tenant namespaces by executing kube… | — |

---

See also: [Modules index](index.md) — every module in this run.

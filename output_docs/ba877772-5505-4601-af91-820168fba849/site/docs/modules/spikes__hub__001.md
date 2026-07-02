# Module — `spikes/HUB-001`

_Domain hint: `Workflow orchestration infrastructure / multi-tenant Temporal deployment spike`_

## Responsibility

This module is an isolated spike/experiment (HUB-001) that prototypes a multi-tenant Temporal workflow engine deployment. It provides infrastructure-as-code (Docker Compose) for running Temporal server, PostgreSQL persistence, UI, and tenant-specific workers, along with a PowerShell script to register per-tenant Temporal namespaces in Kubernetes. Documentation covers acceptance-criteria verification, pod failure recovery, and Kafka integration for end-to-end workflow orchestration. It is standalone with no code-level fan-in or fan-out to other repository modules.

## Public surface

- `docker-compose-temporal.yaml`
- `register-namespaces.ps1`
- `README.md`
- `IMPLEMENTATION_VERIFICATION.md`

## Collaborators

- `temporalio/auto-setup`
- `temporalio/ui`
- `postgres`
- `kubectl`
- `tctl`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/.gitignore` | This .gitignore file specifies patterns for files and directories that should be excluded from Gi… | — |
| `spikes/HUB-001/IMPLEMENTATION_VERIFICATION.md` | Documents the implementation verification status of HUB-001, confirming that all acceptance crite… | — |
| `spikes/HUB-001/README.md` | This README provides comprehensive documentation for the HUB-001 experiment, covering Temporal de… | — |
| `spikes/HUB-001/docker-compose-temporal.yaml` | This Docker Compose configuration file orchestrates a Temporal workflow engine deployment with Po… | — |
| `spikes/HUB-001/register-namespaces.ps1` | PowerShell script that registers Temporal tenant namespaces in a Kubernetes environment. It uses… | — |

---

See also: [Modules index](index.md) — every module in this run.

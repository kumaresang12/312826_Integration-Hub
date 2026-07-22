# Module — `spikes/HUB-001`

_Domain hint: `Temporal workflow orchestration spike / multi-tenant durability validation`_

## Responsibility

This module is an isolated spike/proof-of-concept (HUB-001) that validates Temporal workflow engine capabilities, specifically durability across pod restarts and multi-tenant isolation. It provides a self-contained development environment via Docker Compose (Temporal server, PostgreSQL, web UI, tenant workers), namespace registration tooling for Kubernetes deployments, documentation (README, IMPLEMENTATION_VERIFICATION), and integration guidance for running multi-tenant workflows and journey workers alongside Kafka. Since the graph shows no fan-in or fan-out, this is an experimental sandbox not consumed by other modules in the codebase.

## Public surface

- `docker-compose-temporal.yaml`
- `register-namespaces.ps1`
- `README.md`
- `IMPLEMENTATION_VERIFICATION.md`
- `.gitignore`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/.gitignore` | This .gitignore file specifies patterns for Git to exclude Python bytecode, virtual environments,… | — |
| `spikes/HUB-001/IMPLEMENTATION_VERIFICATION.md` | This is a verification document that confirms the successful implementation and testing of HUB-00… | `verification status for each acceptance criterion`, `current system status (110 workflows: 109 completed, 1 running)`, `resource usage metrics`, … (+1) |
| `spikes/HUB-001/README.md` | This README file documents the HUB-001 spike experiment, which validates Temporal's durability an… | `Temporal cluster deployment instructions`, `multi-tenant workflow execution steps`, `journey worker setup guide`, … (+2) |
| `spikes/HUB-001/docker-compose-temporal.yaml` | Docker Compose configuration file that orchestrates a local Temporal workflow environment with Po… | — |
| `spikes/HUB-001/register-namespaces.ps1` | PowerShell script that registers multiple Temporal tenant namespaces (tenant-acme, tenant-contoso… | — |

---

See also: [Modules index](index.md) — every module in this run.

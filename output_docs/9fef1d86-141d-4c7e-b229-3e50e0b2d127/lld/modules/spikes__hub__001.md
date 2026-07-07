# Module — `spikes/HUB-001` (LLD)

The `spikes/HUB-001` directory houses a self-contained proof-of-concept validating Temporal workflow engine durability and multi-tenant isolation, with zero fan-in and zero fan-out confirming its status as an experimental sandbox. Its responsibility centers on demonstrating that workflows survive pod restarts and that namespace-based tenant separation holds under load, using `docker-compose-temporal.yaml` to stand up PostgreSQL, Temporal server, and web UI locally, while `register-namespaces.ps1` provisions tenant namespaces for Kubernetes deployments. The public surface exposes only configuration and documentation artifacts—no programmatic symbols—making this a reference implementation rather than a library consumed elsewhere in the codebase.

Because this module declares no collaborators and no dependents, it imposes no coupling risk on production paths; engineers can modify or discard the spike without ripple effects. The absence of exported classes or functions aligns with the experimental mandate: `README.md` and `IMPLEMENTATION_VERIFICATION.md` serve as the primary interface, conveying integration patterns for running multi-tenant journey workers alongside Kafka rather than offering reusable abstractions. Anyone evaluating Temporal adoption or troubleshooting durability edge cases will find the working Docker environment and namespace registration scripts directly executable.

For a file-by-file breakdown—including the `.gitignore` exclusions and the full namespace provisioning logic—see the **Codebase Guide** entry for `spikes/HUB-001`.

_Domain hint: `Temporal workflow orchestration spike / multi-tenant durability validation`_

## Responsibility

This module is an isolated spike/proof-of-concept (HUB-001) that validates Temporal workflow engine capabilities, specifically durability across pod restarts and multi-tenant isolation. It provides a self-contained development environment via Docker Compose (Temporal server, PostgreSQL, web UI, tenant workers), namespace registration tooling for Kubernetes deployments, documentation (README, IMPLEMENTATION_VERIFICATION), and integration guidance for running multi-tenant workflows and journey workers alongside Kafka. Since the graph shows no fan-in or fan-out, this is an experimental sandbox not consumed by other modules in the codebase.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 5 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

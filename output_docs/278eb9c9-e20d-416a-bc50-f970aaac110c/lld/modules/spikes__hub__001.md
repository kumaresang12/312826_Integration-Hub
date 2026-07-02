# Module — `spikes/HUB-001` (LLD)

The `spikes/HUB-001` directory delivers a self-contained deployment harness for validating Temporal workflow orchestration across a multi-tenant topology. Its responsibility is purely operational: it provisions a local Temporal cluster via `docker-compose-temporal.yaml` (server, PostgreSQL, UI, and dedicated workers for `acme`, `contoso`, `default`, and `journey` tenants), automates namespace registration through `register-namespaces.ps1`, and documents the verification path in `IMPLEMENTATION_VERIFICATION.md` and `README.md`. With zero fan-in and zero fan-out, this module stands outside the main dependency graph — no other module imports it, and it imports none, making it a true leaf in the operational sense.

The public surface consists entirely of deployment and documentation artifacts: the Compose manifest, the PowerShell registration script, and the two Markdown files. This reflects its spike nature — it exposes no code API, only the infrastructure contract needed to stand up and verify the Temporal stack. The absence of collaborators confirms that HUB-001 is a boundary module intended for manual invocation during spike validation rather than programmatic integration. Engineers reviewing this module should expect to interact with it via Docker CLI and PowerShell rather than through import statements.

For the complete file inventory and per-file purpose statements, consult the Codebase Guide entry for `spikes/HUB-001`.

_Domain hint: `Temporal workflow orchestration infrastructure and multi-tenant deployment spike`_

## Responsibility

Provides the local deployment and verification harness for spike HUB-001 (Temporal Cluster Deployment & Multi-Tenancy). Contains Docker Compose infrastructure for a Temporal stack (server, PostgreSQL, UI, and per-tenant workers for `acme`, `contoso`, `default`, and `journey`), a PowerShell script to register tenant namespaces via `kubectl` and `tctl`, and documentation covering setup, end-to-end run instructions, and acceptance-criteria verification. This module is isolated in the dependency graph — it stands alone as an operational spike environment rather than being imported by other modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 4 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

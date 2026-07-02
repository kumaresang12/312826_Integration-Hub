# Module — `spikes/HUB-001` (LLD)

The `spikes/HUB-001` module carries the responsibility of prototyping a multi-tenant Temporal workflow orchestration deployment, packaged as infrastructure-as-code with Docker Compose orchestration for Temporal server, PostgreSQL, and the Temporal UI. Its public surface comprises `docker-compose-temporal.yaml`, the PowerShell namespace registration script `register-namespaces.ps1`, and two markdown documents (`README.md` and `IMPLEMENTATION_VERIFICATION.md`) that together define the spike's acceptance criteria and verification outcomes. This module exhibits zero fan-in and zero fan-out—it is a leaf experiment with no code-level coupling to any other repository module, making it safe to evaluate or discard without ripple effects.

Because this is a spike, the collaborators listed (`temporalio/auto-setup`, `temporalio/ui`, `postgres`, `kubectl`, `tctl`) are external infrastructure components rather than internal modules. The design deliberately isolates tenant-specific workers and namespace provisioning within the Docker Compose stack, with the PowerShell script automating Kubernetes namespace registration. The verification markdown confirms pod failure recovery and Kafka integration for end-to-end orchestration, signalling that the experiment has satisfied its original goals. Readers needing the lower-level file inventory or purpose summaries should consult the **Codebase Guide** entry for `spikes/HUB-001`, which enumerates all five files and their individual roles in the spike.

_Domain hint: `Workflow orchestration infrastructure / multi-tenant Temporal deployment spike`_

## Responsibility

This module is an isolated spike/experiment (HUB-001) that prototypes a multi-tenant Temporal workflow engine deployment. It provides infrastructure-as-code (Docker Compose) for running Temporal server, PostgreSQL persistence, UI, and tenant-specific workers, along with a PowerShell script to register per-tenant Temporal namespaces in Kubernetes. Documentation covers acceptance-criteria verification, pod failure recovery, and Kafka integration for end-to-end workflow orchestration. It is standalone with no code-level fan-in or fan-out to other repository modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 4 symbol(s) |
| Collaborators | 5 |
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
| `spikes/HUB-001/.gitignore` | This .gitignore file specifies patterns for files and directories that should be excluded from Gi… | — |
| `spikes/HUB-001/IMPLEMENTATION_VERIFICATION.md` | Documents the implementation verification status of HUB-001, confirming that all acceptance crite… | — |
| `spikes/HUB-001/README.md` | This README provides comprehensive documentation for the HUB-001 experiment, covering Temporal de… | — |
| `spikes/HUB-001/docker-compose-temporal.yaml` | This Docker Compose configuration file orchestrates a Temporal workflow engine deployment with Po… | — |
| `spikes/HUB-001/register-namespaces.ps1` | PowerShell script that registers Temporal tenant namespaces in a Kubernetes environment. It uses… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

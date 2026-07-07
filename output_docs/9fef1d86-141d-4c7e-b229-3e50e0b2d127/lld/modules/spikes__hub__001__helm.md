# Module — `spikes/HUB-001/helm` (LLD)

The `spikes/HUB-001/helm` module holds Helm chart values configuration for deploying a Temporal workflow engine instance with Cassandra persistence, scoped to the HUB-001 spike. Its sole public surface is `temporal-values.yaml`, which defines multi-tenant namespace configuration and UI setup for the orchestration layer. With zero fan-in and zero fan-out, this is a true leaf module — no code dependencies flow in or out, consistent with its role as infrastructure-as-config consumed by Helm at deploy time rather than by runtime application modules.

The collaborator references to `temporal` and `cassandra` reflect external service dependencies declared in the values file, not code-level imports. Because this module lives under `spikes/`, it carries the temporal nature of exploratory work: the configuration may graduate to a top-level `deploy/` or `infra/` directory if the spike validates the Temporal integration, or it may be discarded if the architecture pivots. The single-file composition keeps the deployment surface minimal and auditable.

For the file-level breakdown of `temporal-values.yaml` and its declared chart overrides, see the **Codebase Guide** entry for `spikes/HUB-001/helm`.

_Domain hint: `Infrastructure / deployment configuration for workflow orchestration`_

## Responsibility

Provides Helm chart values configuration for deploying a Temporal workflow engine instance backed by Cassandra persistence, including UI setup and multi-tenant namespace configuration. This is an isolated infrastructure/deployment module scoped to the HUB-001 spike, intended to be consumed by Helm at deploy time rather than by other code modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 1 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `temporal-values.yaml`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/helm/temporal-values.yaml` | Helm chart values configuration for deploying Temporal workflow engine with Cassandra as the pers… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__helm.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

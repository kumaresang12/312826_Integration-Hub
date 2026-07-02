# Module — `spikes/HUB-001/helm` (LLD)

The `spikes/HUB-001/helm` directory carries responsibility for configuring a Temporal workflow orchestration deployment with Cassandra persistence in a local development spike. Its sole public surface is `temporal-values.yaml`, which parameterizes the `temporal-helm-chart` and `cassandra` upstream Helm charts for a multi-tenant namespace setup including UI and schema initialization jobs. With zero fan-in and zero fan-out, this module is a leaf in the dependency graph—no other module in the repository imports or depends on its configuration, and it references no internal code beyond the infrastructure collaborators it orchestrates.

This isolation is typical for deployment artifacts in a spike environment: the configuration exists solely to provision external services and does not participate in the codebase's compile-time or runtime dependency structure. Readers unfamiliar with the deployment topology should note that changes here affect only the Kubernetes manifests generated at install time, not application logic. For the complete file listing and line-level purpose statements within this module, consult the **Codebase Guide** entry for `spikes/HUB-001/helm`.

_Domain hint: `Infrastructure / workflow orchestration deployment (Temporal on Kubernetes)`_

## Responsibility

Provides Helm chart configuration values for deploying a Temporal server with Cassandra persistence in a local development spike environment (HUB-001), including UI, schema setup jobs, and multi-tenant namespace configuration. This module is an isolated deployment/infrastructure artifact with no code-level dependencies on other modules in the repository.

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
| `spikes/HUB-001/helm/temporal-values.yaml` | Provides Helm chart configuration values for deploying a Temporal server instance with Cassandra… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__helm.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

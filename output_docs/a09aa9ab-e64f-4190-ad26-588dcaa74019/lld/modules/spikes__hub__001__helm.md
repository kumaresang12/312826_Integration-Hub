# Module — `spikes/HUB-001/helm` (LLD)

The `spikes/HUB-001/helm` module holds deployment configuration for a Temporal workflow orchestration server, exposing a single public artifact: `temporal-values.yaml`. This Helm values file defines the persistence backend (Cassandra), enables the Temporal UI, and declares multi-tenant namespaces for development, staging, and production environments. With zero fan-in and zero fan-out, the module sits entirely outside the repository's code dependency graph—it is consumed by Helm tooling at deploy time rather than imported by other modules, making it a pure leaf in the architectural sense.

The three collaborators listed—Temporal, Temporal UI, and Cassandra—are external runtime dependencies rather than module-level neighbours within the codebase. No other module depends on `spikes/HUB-001/helm`, and it depends on no other module, so changes here affect only the deployment topology, not application logic. This isolation keeps infrastructure concerns cleanly separated from business code, though it also means the values file has no programmatic validation surface within the repository's test or build pipeline.

For the full file listing and authorship details, consult the Codebase Guide entry for `spikes/HUB-001/helm`.

_Domain hint: `Infrastructure / deployment configuration for a workflow orchestration hub`_

## Responsibility

Provides Helm chart values (`temporal-values.yaml`) for deploying a Temporal server with Cassandra persistence and the Temporal UI, defining multi-tenant namespaces for development, staging, and production environments as part of the HUB-001 spike. This module is isolated with no code-level dependents; it is consumed by Helm tooling at deploy time rather than by other modules in the repository.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 1 symbol(s) |
| Collaborators | 3 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `temporal-values.yaml`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/helm/temporal-values.yaml` | Helm chart values file for configuring a Temporal server deployment with Cassandra as the persist… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__helm.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

# Module — `spikes/HUB-001/helm` (LLD)

The `spikes/HUB-001/helm` module carries responsibility for a Temporal server deployment configuration, packaging Helm values that wire Cassandra persistence, enable the Temporal UI, and configure multi-tenant namespace settings for the HUB-001 spike. With zero fan-in and zero fan-out, this module sits in complete isolation from the rest of the codebase — it has no dependent modules and takes no dependencies on application code, making it a pure infrastructure artifact. The public surface consists solely of `temporal-values.yaml`, which declares the collaborators `temporal-helm-chart` and `cassandra` at the deployment layer rather than through code imports.

This isolation is typical for infrastructure-as-code modules inside spike directories, where the deployment configuration exists to stand up external services rather than compose with application logic. The lack of code-level coupling means changes to this Helm configuration cannot introduce layering violations or ripple through module boundaries, though operators must still validate that the Temporal namespace settings align with runtime assumptions elsewhere in the HUB-001 spike. The single-file structure keeps the deployment contract compact and auditable.

For the complete file listing and additional context on how this module fits within the spike's experimental scope, see the Codebase Guide entry for `spikes/HUB-001/helm`.

_Domain hint: `Infrastructure/deployment configuration for workflow orchestration (Temporal)`_

## Responsibility

Provides Helm chart configuration values for deploying a Temporal server instance to Kubernetes as part of the HUB-001 spike, specifying Cassandra as the persistence backend, enabling the Temporal UI, and configuring multi-tenant namespace settings. This module is an isolated deployment configuration artifact with no code-level dependencies on other modules in the repository.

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
| `spikes/HUB-001/helm/temporal-values.yaml` | Provides Helm chart configuration values for deploying a Temporal server instance in Kubernetes,… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__helm.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

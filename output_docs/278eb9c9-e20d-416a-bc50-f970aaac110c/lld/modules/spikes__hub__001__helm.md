# Module — `spikes/HUB-001/helm` (LLD)

The `spikes/HUB-001/helm` directory holds Helm chart configuration for deploying Temporal workflow orchestration infrastructure during the HUB-001 spike. Its sole public surface artifact, `temporal-values.yaml`, wires together three named collaborators—`cassandra` for persistence, `temporal-server` for the workflow runtime, and `temporal-ui` for operator visibility—into a multi-tenant namespace topology. This module exhibits zero code-level fan-in and fan-out, consistent with its role as a deployment boundary rather than a compilable library or service module.

Because this is pure infrastructure configuration, no runtime symbols are exported and no application modules depend on it through import statements. The collaborator references captured here describe Docker service names or Helm chart dependencies, not Go packages or TypeScript modules. Architects reviewing the spike should treat this as the composition root for the Temporal runtime environment, separate from application logic that will consume Temporal's workflow APIs once deployed.

For the full file inventory and any additional YAML or template artifacts that may emerge as the spike evolves, consult the Codebase Guide entry for `spikes/HUB-001/helm`.

_Domain hint: `Infrastructure / deployment configuration for Temporal workflow orchestration`_

## Responsibility

Provides Helm chart configuration values for deploying the Temporal workflow engine as part of the HUB-001 spike, wiring together Cassandra persistence, the Temporal UI, and multi-tenant namespace setup. This is an isolated deployment/infrastructure module with no code-level fan-in or fan-out inside the repo.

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
| `spikes/HUB-001/helm/temporal-values.yaml` | Defines Helm chart configuration values for deploying Temporal workflow engine with Cassandra as… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__helm.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

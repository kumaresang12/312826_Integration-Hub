# Module — `spikes/HUB-001/k8s` (LLD)

The `spikes/HUB-001/k8s` module supplies Kubernetes deployment manifests for tenant-scoped Temporal worker services within the HUB-001 spike, targeting multi-tenant workflow orchestration infrastructure. Its single YAML artifact defines three parallel Deployment resources—`acme-temporal-worker`, `contoso-temporal-worker`, and `default-temporal-worker`—each configured to route workflow tasks to tenant-specific queues and MCP service endpoints across isolated namespaces. This design enforces tenant boundaries at the orchestration layer, preventing cross-tenant task leakage and ensuring that each worker cohort interacts only with its designated `mcp-service` instance.

The module exhibits zero fan-in and zero fan-out because it participates in the build-time dependency graph solely as a declarative artefact consumed by cluster tooling during deployment. No other module imports or depends on its public surface at compile or link time; instead, external systems (`temporal-worker` and `mcp-service`) exist as runtime collaborators referenced by service selectors and environment configuration within the manifests. This isolation is typical for infrastructure-as-code modules that sit at the boundary between application code and operational platform concerns.

For the complete file inventory and deployment topology details, consult the **Codebase Guide** entry for `spikes/HUB-001/k8s`, which enumerates `worker-deployment.yaml` and any additional manifests or overlays introduced as the spike evolves.

_Domain hint: `Multi-tenant workflow orchestration infrastructure (Temporal on Kubernetes)`_

## Responsibility

Provides Kubernetes deployment manifests for tenant-scoped Temporal worker services in the HUB-001 spike. Defines three parallel Deployment resources (`acme-temporal-worker`, `contoso-temporal-worker`, `default-temporal-worker`) that run Temporal workers, each bound to tenant-specific task queues and MCP service endpoints across isolated namespaces. This module is isolated in the dependency graph and consumed at deploy time by cluster tooling rather than by other code modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 3 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `acme-temporal-worker`
- `contoso-temporal-worker`
- `default-temporal-worker`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/k8s/worker-deployment.yaml` | Defines Kubernetes Deployment resources for Temporal worker services across three tenant namespac… | `acme-temporal-worker`, `contoso-temporal-worker`, `default-temporal-worker` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__k8s.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

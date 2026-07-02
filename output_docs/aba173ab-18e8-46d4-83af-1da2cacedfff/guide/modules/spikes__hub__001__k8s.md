# Module — `spikes/HUB-001/k8s`

_Domain hint: `Multi-tenant workflow orchestration infrastructure (Temporal on Kubernetes)`_

## Responsibility

Provides Kubernetes deployment manifests for tenant-scoped Temporal worker services in the HUB-001 spike. Defines three parallel Deployment resources (`acme-temporal-worker`, `contoso-temporal-worker`, `default-temporal-worker`) that run Temporal workers, each bound to tenant-specific task queues and MCP service endpoints across isolated namespaces. This module is isolated in the dependency graph and consumed at deploy time by cluster tooling rather than by other code modules.

## Public surface

- `acme-temporal-worker`
- `contoso-temporal-worker`
- `default-temporal-worker`

## Collaborators

- `temporal-worker`
- `mcp-service`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/k8s/worker-deployment.yaml` | Defines Kubernetes Deployment resources for Temporal worker services across three tenant namespac… | `acme-temporal-worker`, `contoso-temporal-worker`, `default-temporal-worker` |

---

See also: [Modules index](index.md) — every module in this run.

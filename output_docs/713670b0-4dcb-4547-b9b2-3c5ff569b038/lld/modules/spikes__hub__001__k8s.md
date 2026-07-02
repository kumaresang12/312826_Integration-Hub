# Module — `spikes/HUB-001/k8s` (LLD)

The `spikes/HUB-001/k8s` module is an infrastructure-as-code artifact that declares Kubernetes deployment manifests for per-tenant Temporal worker pods. It exports three named deployments—`temporal-worker-acme`, `temporal-worker-contoso`, and `temporal-worker-default`—each configured to poll a dedicated Temporal task queue and execute workflow and activity code via the `app.services.temporal_worker` process. This spike explores a topology where tenant isolation is achieved at the worker-pod level rather than through shared process multiplexing, trading pod density for clearer blast radius boundaries.

Fan-in and fan-out are both zero because this module contains only declarative YAML that references collaborators (the `app.services.temporal_worker` entry point, the external Temporal service, and the MCP service) without importing them as compile-time dependencies. The single `worker-deployment.yaml` file encodes the full deployment surface, making this module a leaf artifact from the dependency graph's perspective—it consumes the worker binary and external APIs but no other modules depend on it.

For the detailed file list and purpose statement, see the **Codebase Guide** entry for `spikes/HUB-001/k8s`.

_Domain hint: `Multi-tenant workflow orchestration infrastructure (Temporal worker deployment)`_

## Responsibility

Provides Kubernetes deployment manifests that run per-tenant Temporal worker pods (for `acme`, `contoso`, and `default` namespaces), each invoking the `app.services.temporal_worker` process to poll Temporal task queues and execute workflow/activity code that interacts with the MCP service. This module is an isolated infrastructure-as-code artifact used for spike HUB-001 to demonstrate tenant-isolated worker deployment topology.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 3 symbol(s) |
| Collaborators | 3 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `temporal-worker-acme`
- `temporal-worker-contoso`
- `temporal-worker-default`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/k8s/worker-deployment.yaml` | Defines Kubernetes Deployment manifests for Temporal workers serving three tenant namespaces (acm… | `temporal-worker-acme Deployment`, `temporal-worker-contoso Deployment`, `temporal-worker-default Deployment` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__k8s.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

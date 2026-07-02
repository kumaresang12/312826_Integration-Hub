# Module — `spikes/HUB-001/k8s`

_Domain hint: `Multi-tenant workflow orchestration infrastructure (Temporal worker deployment)`_

## Responsibility

Provides Kubernetes deployment manifests that run per-tenant Temporal worker pods (for `acme`, `contoso`, and `default` namespaces), each invoking the `app.services.temporal_worker` process to poll Temporal task queues and execute workflow/activity code that interacts with the MCP service. This module is an isolated infrastructure-as-code artifact used for spike HUB-001 to demonstrate tenant-isolated worker deployment topology.

## Public surface

- `temporal-worker-acme`
- `temporal-worker-contoso`
- `temporal-worker-default`

## Collaborators

- `app.services.temporal_worker`
- `Temporal service`
- `MCP service`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/k8s/worker-deployment.yaml` | Defines Kubernetes Deployment manifests for Temporal workers serving three tenant namespaces (acm… | `temporal-worker-acme Deployment`, `temporal-worker-contoso Deployment`, `temporal-worker-default Deployment` |

---

See also: [Modules index](index.md) — every module in this run.

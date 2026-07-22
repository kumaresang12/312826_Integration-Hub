# Module — `spikes/HUB-001/k8s`

_Domain hint: `multi-tenant workflow orchestration infrastructure (Temporal workers on Kubernetes)`_

## Responsibility

Provides Kubernetes Deployment manifests for the HUB-001 spike's Temporal worker fleet, defining per-tenant worker deployments (`temporal-worker-acme`, `temporal-worker-contoso`, `temporal-worker-default`) with tenant-scoped namespaces, environment configuration for Temporal server connectivity, PostgreSQL access, and MCP service endpoints (fetch, time, filesystem). This is an isolated infrastructure/deployment module with no code-level fan-in or fan-out; it declaratively wires runtime workers running `app.services.temporal_worker` to their supporting services in each tenant environment.

## Public surface

- `temporal-worker-acme`
- `temporal-worker-contoso`
- `temporal-worker-default`

## Collaborators

- `app.services.temporal_worker`
- `temporal-server`
- `postgres`
- `mcp-server-fetch`
- `mcp-server-time`
- `mcp-server-filesystem`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/k8s/worker-deployment.yaml` | Defines Kubernetes Deployment manifests for Temporal workers across three tenant namespaces (acme… | `temporal-worker-acme`, `temporal-worker-contoso`, `temporal-worker-default` |

---

See also: [Modules index](index.md) — every module in this run.

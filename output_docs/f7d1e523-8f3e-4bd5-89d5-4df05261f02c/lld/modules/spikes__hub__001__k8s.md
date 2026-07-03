# Module — `spikes/HUB-001/k8s` (LLD)

The `spikes/HUB-001/k8s` module sits at the deployment boundary, holding the Kubernetes manifests that instantiate Temporal worker pods (`temporal-worker-acme`, `temporal-worker-contoso`, `temporal-worker-default`) for the HUB-001 multi-tenant workflow orchestration spike. Its responsibility is purely declarative: it wires the runtime containers running `app.services.temporal_worker` to their supporting infrastructure—`temporal-server`, `postgres`, and the three MCP service endpoints (`mcp-server-fetch`, `mcp-server-time`, `mcp-server-filesystem`)—without introducing any code-level coupling. The substrate reports zero fan-in and zero fan-out because this module contains configuration (`worker-deployment.yaml`), not importable code; it has no dependent modules and no dependency modules in the traditional sense.

The public surface—three deployment names—reflects the per-tenant isolation strategy: each tenant namespace gets its own worker pod fleet with environment variables scoped to that tenant's Temporal queue and PostgreSQL credentials. The collaborator list captures the runtime adjacency at container orchestration level, not static import relationships, which is typical for a deployment composition root. Because this is an infrastructure module in a spike directory, the configuration remains deliberately minimal and tenant-hardcoded; productionizing would require templating or Helm charts to avoid duplication across `worker-deployment.yaml`.

For the files inside this module and their individual purposes, see the Codebase Guide entry for `spikes/HUB-001/k8s`.

_Domain hint: `multi-tenant workflow orchestration infrastructure (Temporal workers on Kubernetes)`_

## Responsibility

Provides Kubernetes Deployment manifests for the HUB-001 spike's Temporal worker fleet, defining per-tenant worker deployments (`temporal-worker-acme`, `temporal-worker-contoso`, `temporal-worker-default`) with tenant-scoped namespaces, environment configuration for Temporal server connectivity, PostgreSQL access, and MCP service endpoints (fetch, time, filesystem). This is an isolated infrastructure/deployment module with no code-level fan-in or fan-out; it declaratively wires runtime workers running `app.services.temporal_worker` to their supporting services in each tenant environment.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 3 symbol(s) |
| Collaborators | 6 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `temporal-worker-acme`
- `temporal-worker-contoso`
- `temporal-worker-default`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/k8s/worker-deployment.yaml` | Defines Kubernetes Deployment manifests for Temporal workers across three tenant namespaces (acme… | `temporal-worker-acme`, `temporal-worker-contoso`, `temporal-worker-default` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__k8s.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

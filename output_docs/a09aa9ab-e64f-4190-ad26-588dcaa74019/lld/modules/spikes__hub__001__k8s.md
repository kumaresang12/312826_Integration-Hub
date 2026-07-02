# Module — `spikes/HUB-001/k8s` (LLD)

The `spikes/HUB-001/k8s` module holds Kubernetes deployment manifests for the HUB-001 multi-tenant Temporal orchestration spike. Its public surface consists of three worker Deployment resources—`temporal-worker-acme`, `temporal-worker-contoso`, and `temporal-worker-default`—each targeting a separate namespace to validate isolated workflow execution per tenant. The module has zero fan-in and zero fan-out in the code dependency graph because it is consumed directly by cluster tooling (kubectl or CI pipelines) rather than imported by application modules, making it a deployment artifact rather than a code collaborator.

The single YAML file, `worker-deployment.yaml`, references the `temporalio/auto-setup` image and a `temporal-worker-config` ConfigMap to supply environment configuration, resource limits, and health-check endpoints for each worker. Because this module sits outside the runtime dependency tree, changes here propagate through infrastructure apply steps rather than compile-time boundaries, and reviewers should verify that namespace isolation, resource quotas, and ConfigMap references align with the intended multi-tenant constraints of the spike.

For the complete file inventory and deeper context on how this module fits into the HUB-001 experiment, consult the **Codebase Guide** entry for `spikes/HUB-001/k8s`.

_Domain hint: `Multi-tenant workflow orchestration infrastructure (Temporal on Kubernetes)`_

## Responsibility

Provides Kubernetes deployment manifests for the HUB-001 spike, defining per-tenant Temporal worker Deployments across three namespaces (acme, contoso, default) with resource limits, health checks, and environment configuration to validate multi-tenant workflow execution. This module is isolated in the dependency graph and is consumed directly by cluster tooling (kubectl/CI) rather than by other code modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 3 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `temporal-worker-acme`
- `temporal-worker-contoso`
- `temporal-worker-default`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/k8s/worker-deployment.yaml` | Defines Kubernetes Deployment manifests for Temporal workers distributed across three tenant name… | `Deployment: temporal-worker-acme`, `Deployment: temporal-worker-contoso`, `Deployment: temporal-worker-default` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__k8s.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

# Module — `spikes/HUB-001/k8s`

_Domain hint: `Multi-tenant workflow orchestration infrastructure (Temporal on Kubernetes)`_

## Responsibility

Provides Kubernetes deployment manifests for the HUB-001 spike, defining per-tenant Temporal worker Deployments across three namespaces (acme, contoso, default) with resource limits, health checks, and environment configuration to validate multi-tenant workflow execution. This module is isolated in the dependency graph and is consumed directly by cluster tooling (kubectl/CI) rather than by other code modules.

## Public surface

- `temporal-worker-acme`
- `temporal-worker-contoso`
- `temporal-worker-default`

## Collaborators

- `temporalio/auto-setup image`
- `temporal-worker-config ConfigMap`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/k8s/worker-deployment.yaml` | Defines Kubernetes Deployment manifests for Temporal workers distributed across three tenant name… | `Deployment: temporal-worker-acme`, `Deployment: temporal-worker-contoso`, `Deployment: temporal-worker-default` |

---

See also: [Modules index](index.md) — every module in this run.

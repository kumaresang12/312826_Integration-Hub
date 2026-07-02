# Module — `spikes/HUB-001/k8s`

_Domain hint: `Multi-tenant workflow orchestration infrastructure (Temporal on Kubernetes)`_

## Responsibility

Provides Kubernetes deployment manifests for running Temporal workers in a multi-tenant configuration. Defines three separate `Deployment` resources (`acme-worker-deployment`, `contoso-worker-deployment`, `default-worker-deployment`) that spawn tenant-scoped worker instances, each polling its own task queue. This module is an isolated infrastructure/deployment artifact with no code-level dependencies on other modules in the repo.

## Public surface

- `acme-worker-deployment`
- `contoso-worker-deployment`
- `default-worker-deployment`

## Collaborators

- `temporal-service`
- `worker-container-image`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/k8s/worker-deployment.yaml` | Defines Kubernetes Deployment configurations for Temporal worker instances across three tenant na… | `acme-worker-deployment`, `contoso-worker-deployment`, `default-worker-deployment` |

---

See also: [Modules index](index.md) — every module in this run.

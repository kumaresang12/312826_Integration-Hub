# Module — `k8s/overlays/sandbox`

_Domain hint: `Kubernetes deployment configuration / sandbox environment provisioning for integration-hub`_

## Responsibility

Provides the Kustomize sandbox overlay for the integration-hub Kubernetes deployment, patching base resources with sandbox-appropriate settings such as a single replica, reduced resource limits, and constrained HPA scaling (1-3 replicas) with specific CPU/memory utilization targets. This module is isolated in the dependency graph and consumes only base Kubernetes resources referenced by its `kustomization.yaml`.

## Public surface

- `kustomization.yaml`
- `deployment-patch.yaml`
- `hpa-patch.yaml`

## Collaborators

- `k8s/base (referenced base resources)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/overlays/sandbox/deployment-patch.yaml` | Provides a Kustomize patch for the integration-hub Deployment in the sandbox environment, configu… | `Deployment patch configuration for api container` |
| `k8s/overlays/sandbox/hpa-patch.yaml` | Defines a Kustomize patch for the HorizontalPodAutoscaler in the sandbox overlay, configuring int… | `HorizontalPodAutoscaler patch configuration` |
| `k8s/overlays/sandbox/kustomization.yaml` | Defines a Kustomize overlay configuration for the test environment that applies patches to base K… | `Kustomize configuration` |

---

See also: [Modules index](index.md) — every module in this run.

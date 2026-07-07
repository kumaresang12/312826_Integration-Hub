# Module — `k8s/overlays/performance`

_Domain hint: `Kubernetes deployment / infrastructure-as-code for the integration-hub service`_

## Responsibility

Provides a Kustomize overlay for performance/production-tier deployment of the `integration-hub` service, layering environment-specific patches on top of the base Kubernetes manifests. It scales the deployment to 3 replicas with elevated CPU/memory limits, configures a HorizontalPodAutoscaler with 3-10 replica bounds and utilization targets, and enforces a PodDisruptionBudget to maintain availability during voluntary disruptions. This overlay is self-contained (no inter-module dependencies in the graph) and is consumed directly by `kubectl`/`kustomize` tooling rather than other code modules.

## Public surface

- `kustomization.yaml`
- `deployment-patch.yaml`
- `hpa-patch.yaml`
- `pdb-patch.yaml`

## Collaborators

- `k8s/base`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/overlays/performance/deployment-patch.yaml` | Defines a Kustomize patch for the integration-hub deployment in the performance overlay, configur… | `Deployment patch for integration-hub` |
| `k8s/overlays/performance/hpa-patch.yaml` | Defines Kustomize patch for HorizontalPodAutoscaler configuration in the performance overlay, set… | `HorizontalPodAutoscaler` |
| `k8s/overlays/performance/kustomization.yaml` | Defines a Kustomize overlay configuration for the production environment. It references base Kube… | `production Kustomize overlay configuration` |
| `k8s/overlays/performance/pdb-patch.yaml` | Defines a PodDisruptionBudget configuration for the performance overlay environment, ensuring a m… | `PodDisruptionBudget resource configuration` |

---

See also: [Modules index](index.md) — every module in this run.

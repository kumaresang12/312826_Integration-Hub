# Module — `k8s/overlays/production`

_Domain hint: `Infrastructure / Kubernetes deployment configuration for integration-hub production environment`_

## Responsibility

Provides the Kustomize production overlay for the integration-hub Kubernetes deployment, layering environment-specific patches over base manifests to configure production-grade replica counts (4 replicas), elevated CPU/memory resource limits, autoscaling bounds (4–10 replicas via HPA), and high-availability guarantees (PodDisruptionBudget with minAvailable of 2). This module is isolated in the dependency graph and consumed directly by Kustomize/kubectl tooling rather than other code modules.

## Public surface

- `kustomization.yaml`
- `deployment-patch.yaml`
- `hpa-patch.yaml`
- `pdb-patch.yaml`

## Collaborators

- `k8s base resources (referenced by kustomization.yaml)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/overlays/production/deployment-patch.yaml` | Defines Kubernetes deployment patches for the integration-hub production overlay, specifying 4 re… | `Deployment configuration` |
| `k8s/overlays/production/hpa-patch.yaml` | Defines a Kubernetes HorizontalPodAutoscaler configuration patch for the production environment,… | `HorizontalPodAutoscaler` |
| `k8s/overlays/production/kustomization.yaml` | Defines a Kustomize overlay for the performance environment, applying base Kubernetes resources w… | `Customized Kubernetes manifests for performance environment` |
| `k8s/overlays/production/kustomization.yaml` | Defines a Kustomize overlay for the performance environment, applying base Kubernetes resources w… | `Customized Kubernetes manifests for performance environment` |
| `k8s/overlays/production/pdb-patch.yaml` | Defines a Kubernetes PodDisruptionBudget resource for the production environment that ensures a m… | `PodDisruptionBudget` |
| `k8s/overlays/production/pdb-patch.yaml` | Defines a Kubernetes PodDisruptionBudget resource for the production environment that ensures a m… | `PodDisruptionBudget` |

---

See also: [Modules index](index.md) — every module in this run.

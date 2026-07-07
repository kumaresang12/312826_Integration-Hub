# Module — `k8s/overlays/production`

_Domain hint: `Kubernetes deployment / production infrastructure configuration for integration-hub`_

## Responsibility

Provides the Kustomize production overlay for the integration-hub Kubernetes deployment, layering environment-specific patches over the base manifests. It scales the deployment to 4 replicas with increased CPU/memory limits, configures the HorizontalPodAutoscaler to scale between 4 and 10 replicas, and enforces a PodDisruptionBudget requiring at least 2 available pods to guarantee high availability during voluntary disruptions.

## Public surface

- `kustomization.yaml (production overlay)`
- `Deployment patch`
- `HorizontalPodAutoscaler patch`
- `PodDisruptionBudget patch`

## Collaborators

- `k8s/base`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/overlays/production/deployment-patch.yaml` | Defines Kubernetes deployment patches for the integration-hub production overlay, specifying 4 re… | `Deployment configuration` |
| `k8s/overlays/production/hpa-patch.yaml` | Defines a Kubernetes HorizontalPodAutoscaler configuration patch for the production environment,… | `HorizontalPodAutoscaler` |
| `k8s/overlays/production/kustomization.yaml` | Defines a Kustomize overlay configuration for the production environment. It references base Kube… | `production Kustomize overlay configuration` |
| `k8s/overlays/production/pdb-patch.yaml` | Defines a Kubernetes PodDisruptionBudget resource for the production environment that ensures a m… | `PodDisruptionBudget` |

---

See also: [Modules index](index.md) — every module in this run.

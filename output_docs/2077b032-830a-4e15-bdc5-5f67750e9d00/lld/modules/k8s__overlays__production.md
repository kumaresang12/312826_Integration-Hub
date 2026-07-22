# Module — `k8s/overlays/production` (LLD)

The `k8s/overlays/production` module encapsulates the production-specific Kustomize overlay for the integration-hub deployment, layering four strategic patches—`deployment-patch.yaml`, `hpa-patch.yaml`, and `pdb-patch.yaml`—over the base Kubernetes resources referenced in `kustomization.yaml`. This overlay enforces production-grade operational posture: four replicas at steady state, elevated CPU and memory limits to accommodate peak load, and a HorizontalPodAutoscaler configured for 4–10 replicas to handle traffic surges. The inclusion of a PodDisruptionBudget with `minAvailable: 2` ensures high availability during voluntary disruptions such as node drains or rolling updates.

With zero fan-in and zero fan-out, this module occupies a terminal position in the dependency graph—it is consumed directly by Kustomize and `kubectl apply` tooling rather than imported by other code modules. The one collaborator entry points to the shared base manifests, establishing a clean layering where environment-specific overrides remain decoupled from the foundational resource definitions. This isolation simplifies environment promotion workflows and prevents cross-environment configuration leakage.

For the complete file manifest and additional per-file metadata, consult the **Codebase Guide** entry for `k8s/overlays/production`.

_Domain hint: `Infrastructure / Kubernetes deployment configuration for integration-hub production environment`_

## Responsibility

Provides the Kustomize production overlay for the integration-hub Kubernetes deployment, layering environment-specific patches over base manifests to configure production-grade replica counts (4 replicas), elevated CPU/memory resource limits, autoscaling bounds (4–10 replicas via HPA), and high-availability guarantees (PodDisruptionBudget with minAvailable of 2). This module is isolated in the dependency graph and consumed directly by Kustomize/kubectl tooling rather than other code modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 6 |
| Public surface | 4 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `kustomization.yaml`
- `deployment-patch.yaml`
- `hpa-patch.yaml`
- `pdb-patch.yaml`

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/k8s__overlays__production.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

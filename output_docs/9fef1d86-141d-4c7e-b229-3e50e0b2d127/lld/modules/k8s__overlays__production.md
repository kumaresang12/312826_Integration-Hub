# Module — `k8s/overlays/production` (LLD)

The `k8s/overlays/production` directory serves as the Kustomize production overlay, layering environment-specific patches atop the `k8s/base` manifests to enforce high-availability constraints and resource allocation policies. It scales the integration-hub deployment to 4 replicas with elevated CPU and memory limits, configures a HorizontalPodAutoscaler to govern scaling between 4 and 10 replicas based on observed load, and introduces a PodDisruptionBudget that mandates at least 2 pods remain available during voluntary disruptions—guaranteeing continued service during rolling updates or node drains.

The public surface comprises four YAML artifacts: `kustomization.yaml` orchestrates the overlay composition, while `deployment-patch.yaml`, `hpa-patch.yaml`, and `pdb-patch.yaml` each apply targeted modifications to their respective resource kinds. This module exhibits zero fan-in and fan-out in the analyzed codebase because Kustomize overlays are consumed by the `kubectl apply -k` workflow rather than imported as code dependencies; the sole collaborator relationship with `k8s/base` reflects the directory reference in `kustomization.yaml` but does not manifest as a compile-time or runtime import edge.

For a complete listing of the four files within this module and their individual purposes, consult the Codebase Guide entry for `k8s/overlays/production`.

_Domain hint: `Kubernetes deployment / production infrastructure configuration for integration-hub`_

## Responsibility

Provides the Kustomize production overlay for the integration-hub Kubernetes deployment, layering environment-specific patches over the base manifests. It scales the deployment to 4 replicas with increased CPU/memory limits, configures the HorizontalPodAutoscaler to scale between 4 and 10 replicas, and enforces a PodDisruptionBudget requiring at least 2 available pods to guarantee high availability during voluntary disruptions.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 4 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `kustomization.yaml (production overlay)`
- `Deployment patch`
- `HorizontalPodAutoscaler patch`
- `PodDisruptionBudget patch`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/overlays/production/deployment-patch.yaml` | Defines Kubernetes deployment patches for the integration-hub production overlay, specifying 4 re… | `Deployment configuration` |
| `k8s/overlays/production/hpa-patch.yaml` | Defines a Kubernetes HorizontalPodAutoscaler configuration patch for the production environment,… | `HorizontalPodAutoscaler` |
| `k8s/overlays/production/kustomization.yaml` | Defines a Kustomize overlay configuration for the production environment. It references base Kube… | `production Kustomize overlay configuration` |
| `k8s/overlays/production/pdb-patch.yaml` | Defines a Kubernetes PodDisruptionBudget resource for the production environment that ensures a m… | `PodDisruptionBudget` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/k8s__overlays__production.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

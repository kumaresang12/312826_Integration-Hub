# Module — `k8s/overlays/sandbox` (LLD)

The `k8s/overlays/sandbox` module delivers a Kustomize overlay that transforms the base integration-hub Kubernetes resources for a sandbox environment, constraining replica count to one, imposing reduced memory and CPU limits, and configuring a horizontal pod autoscaler to scale between one and three replicas. Its public surface—`kustomization.yaml`, `deployment-patch.yaml`, and `hpa-patch.yaml`—references `k8s/base` as its sole collaborator, applying strategic merge patches to the Deployment and HPA manifests defined there. Zero fan-in and zero fan-out place this module at the periphery of the dependency graph; no other module consumes it, and it consumes no programmatic dependencies beyond declarative base resource references.

This isolation is typical of environment overlays in a Kustomize project: each overlay remains a leaf module, pulling base definitions and applying environment-specific tuning without introducing cyclic dependencies or exposing exported symbols to the rest of the codebase. The sandbox overlay's HPA patch targets CPU utilization at 70% and memory at 80%, values that reflect the constrained infrastructure footprint appropriate for integration testing rather than production load. Readers seeking the complete file inventory and individual patch logic should consult the **Codebase Guide** entry for `k8s/overlays/sandbox`, which enumerates the YAML manifests and their line-level purposes.

_Domain hint: `Kubernetes deployment configuration / sandbox environment provisioning for integration-hub`_

## Responsibility

Provides the Kustomize sandbox overlay for the integration-hub Kubernetes deployment, patching base resources with sandbox-appropriate settings such as a single replica, reduced resource limits, and constrained HPA scaling (1-3 replicas) with specific CPU/memory utilization targets. This module is isolated in the dependency graph and consumes only base Kubernetes resources referenced by its `kustomization.yaml`.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 3 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `kustomization.yaml`
- `deployment-patch.yaml`
- `hpa-patch.yaml`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/overlays/sandbox/deployment-patch.yaml` | Provides a Kustomize patch for the integration-hub Deployment in the sandbox environment, configu… | `Deployment patch configuration for api container` |
| `k8s/overlays/sandbox/hpa-patch.yaml` | Defines a Kustomize patch for the HorizontalPodAutoscaler in the sandbox overlay, configuring int… | `HorizontalPodAutoscaler patch configuration` |
| `k8s/overlays/sandbox/kustomization.yaml` | Defines a Kustomize overlay configuration for the test environment that applies patches to base K… | `Kustomize configuration` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/k8s__overlays__sandbox.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

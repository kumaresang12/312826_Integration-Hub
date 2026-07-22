# Module — `k8s` (LLD)

The `k8s` module contains the top-level Kustomize configuration that pins the deployment image and composes overlays from its `base` collaborator. It exports a single `Kustomization` manifest that references `reinvention-ai/integration-hub:latest` and aggregates resources defined in the underlying base layer. Because this module lives outside the runtime code dependency graph—it has zero fan-in and zero fan-out—it functions as deployment metadata consumed by kubectl and kustomize tooling rather than by application code.

With only one file (`kustomization.yaml`) and no degraded artifacts, the module carries minimal surface area and serves a narrow responsibility: orchestrating Kubernetes resource generation for the integration-hub service. The single collaborator relationship with `base` reflects a typical Kustomize overlay pattern where environment-specific configuration delegates to shared resource definitions. No other modules depend on `k8s`, reinforcing its role as a leaf in the build-time composition tree rather than a runtime component.

For the complete file listing and per-file purpose statements inside this module, consult the **Codebase Guide entry for `k8s`**.

_Domain hint: `Kubernetes deployment / DevOps configuration for the integration-hub service`_

## Responsibility

Provides the top-level Kustomize configuration for deploying the integration-hub application to Kubernetes. It aggregates resources from a `base` overlay and pins the container image (`reinvention-ai/integration-hub:latest`) used by the deployment. This module is isolated in the code dependency graph — it is consumed by Kubernetes tooling (kubectl/kustomize) rather than by other code modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 1 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `Kustomization`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/kustomization.yaml` | This file serves as the top-level Kustomize configuration for deploying the integration-hub appli… | `Kustomization` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/k8s.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

# Module — `k8s/overlays/development` (LLD)

The `k8s/overlays/development` module holds the Kustomize overlay that tailors the integration-hub service for development deployments, applying environment-specific patches over the shared `k8s/base` manifests. Its public surface consists of three YAML files: `kustomization.yaml` orchestrates the overlay, while `deployment-patch.yaml` and `hpa-patch.yaml` reduce replica counts and adjust resource limits to suit a non-production workload profile. This module exhibits zero fan-in and zero fan-out at the code level because it is pure declarative infrastructure—no other module imports or depends on it programmatically, and it declares no code-level dependencies beyond referencing `k8s/base` as a Kustomize base.

The single collaborator, `k8s/base`, provides the foundational manifests that this overlay refines. Because Kustomize composition happens at deployment time rather than compile time, the dependency relationship exists in the YAML layer but does not appear as a module-level import or export. Readers navigating the repository should recognize that while this module is isolated from the application's runtime dependency graph, it tightly couples deployment topology to the base definitions—any breaking change in `k8s/base` will propagate here.

For a complete file listing and individual file purposes within `k8s/overlays/development`, consult the Codebase Guide entry for this module.

_Domain hint: `Kubernetes deployment / infrastructure configuration`_

## Responsibility

Provides the Kustomize overlay for the development environment of the integration-hub service, layering environment-specific patches (reduced replica counts, development-appropriate resource limits, and HPA scaling parameters) on top of the base Kubernetes manifests. It is an isolated deployment configuration module with no code-level dependencies.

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
| `k8s/overlays/development/deployment-patch.yaml` | Patches the integration-hub Deployment specifically for the development environment, configuring… | `Deployment patch configuration for api container` |
| `k8s/overlays/development/hpa-patch.yaml` | Defines a HorizontalPodAutoscaler patch for the development environment, configuring replica scal… | `HorizontalPodAutoscaler patch configuration` |
| `k8s/overlays/development/kustomization.yaml` | Defines a Kustomize overlay configuration for the test environment that applies patches to base K… | `Kustomize configuration` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/k8s__overlays__development.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

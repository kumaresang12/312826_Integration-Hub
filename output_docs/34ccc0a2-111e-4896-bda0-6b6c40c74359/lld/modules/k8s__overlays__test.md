# Module — `k8s/overlays/test` (LLD)

The `k8s/overlays/test` module carries the responsibility of producing deployment manifests for the test environment by layering environment-specific patches over the shared `k8s/base` Kustomize configuration. It composes `kustomization.yaml` with two patch files—`deployment-patch.yaml` for replica counts and resource limits, and `hpa-patch.yaml` for scaling thresholds—forming a complete, environment-specific deployment artifact. This overlay is a leaf module with zero fan-in and zero fan-out in the code dependency graph; no other module imports it, and it consumes only `k8s/base` as a Kustomize reference rather than a conventional code dependency.

The public surface consists of three declarative files that the Kustomize toolchain reads: the main `kustomization.yaml` and the two patch manifests. Because this is infrastructure-as-code, "public" means these files are the entry points for `kubectl apply -k` or CI/CD pipelines targeting the test cluster. The single collaborator, `k8s/base`, supplies the canonical Deployment and HPA definitions that this overlay then modifies. Developers modifying test-environment scaling behavior or resource quotas will edit `hpa-patch.yaml` and `deployment-patch.yaml` here, leaving the base definitions unchanged for other overlays.

For a complete file listing and per-file summaries within `k8s/overlays/test`, consult the Codebase Guide entry for this module, which enumerates all seven YAML and configuration artifacts in the directory.

_Domain hint: `Kubernetes deployment / infrastructure-as-code for the test environment`_

## Responsibility

Provides the Kustomize overlay for the test/development environment of the integration-hub service, composing the base Kubernetes manifests with environment-specific patches for the Deployment (replica count and resource limits) and the HorizontalPodAutoscaler (scaling parameters). This module is a leaf in the module graph — it is not imported by other code modules and consumes only the shared Kustomize base.

## At a glance

| Dimension | Value |
|---|---|
| Files | 7 |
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
| `k8s/overlays/test/deployment-patch.yaml` | Patches the integration-hub Deployment specifically for the development environment, configuring… | `Deployment patch configuration for api container` |
| `k8s/overlays/test/deployment-patch.yaml` | Patches the integration-hub Deployment specifically for the development environment, configuring… | `Deployment patch configuration for api container` |
| `k8s/overlays/test/hpa-patch.yaml` | Defines a HorizontalPodAutoscaler patch for the development environment, configuring replica scal… | `HorizontalPodAutoscaler patch configuration` |
| `k8s/overlays/test/hpa-patch.yaml` | Defines a HorizontalPodAutoscaler patch for the development environment, configuring replica scal… | `HorizontalPodAutoscaler patch configuration` |
| `k8s/overlays/test/kustomization.yaml` | Kustomize overlay configuration for the development environment. It references base Kubernetes re… | `Kustomized Kubernetes manifests for development environment` |
| `k8s/overlays/test/kustomization.yaml` | Kustomize overlay configuration for the development environment. It references base Kubernetes re… | `Kustomized Kubernetes manifests for development environment` |
| `k8s/overlays/test/kustomization.yaml` | Kustomize overlay configuration for the development environment. It references base Kubernetes re… | `Kustomized Kubernetes manifests for development environment` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/k8s__overlays__test.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

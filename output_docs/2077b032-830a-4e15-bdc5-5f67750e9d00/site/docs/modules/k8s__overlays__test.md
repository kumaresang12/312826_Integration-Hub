# Module — `k8s/overlays/test`

_Domain hint: `Kubernetes deployment / infrastructure-as-code for the test environment`_

## Responsibility

Provides the Kustomize overlay for the test/development environment of the integration-hub service, composing the base Kubernetes manifests with environment-specific patches for the Deployment (replica count and resource limits) and the HorizontalPodAutoscaler (scaling parameters). This module is a leaf in the module graph — it is not imported by other code modules and consumes only the shared Kustomize base.

## Public surface

- `kustomization.yaml`
- `deployment-patch.yaml`
- `hpa-patch.yaml`

## Collaborators

- `k8s/base`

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

See also: [Modules index](index.md) — every module in this run.

# Module — `k8s/overlays/development`

_Domain hint: `Kubernetes deployment / infrastructure configuration`_

## Responsibility

Provides the Kustomize overlay for the development environment of the integration-hub service, layering environment-specific patches (reduced replica counts, development-appropriate resource limits, and HPA scaling parameters) on top of the base Kubernetes manifests. It is an isolated deployment configuration module with no code-level dependencies.

## Public surface

- `kustomization.yaml`
- `deployment-patch.yaml`
- `hpa-patch.yaml`

## Collaborators

- `k8s/base`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/overlays/development/deployment-patch.yaml` | Patches the integration-hub Deployment specifically for the development environment, configuring… | `Deployment patch configuration for api container` |
| `k8s/overlays/development/hpa-patch.yaml` | Defines a HorizontalPodAutoscaler patch for the development environment, configuring replica scal… | `HorizontalPodAutoscaler patch configuration` |
| `k8s/overlays/development/kustomization.yaml` | Defines a Kustomize overlay configuration for the test environment that applies patches to base K… | `Kustomize configuration` |

---

See also: [Modules index](index.md) — every module in this run.

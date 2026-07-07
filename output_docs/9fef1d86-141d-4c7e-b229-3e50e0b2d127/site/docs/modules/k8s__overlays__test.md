# Module — `k8s/overlays/test`

_Domain hint: `Kubernetes deployment configuration / DevOps for the integration-hub service test environment`_

## Responsibility

Provides the Kustomize overlay for the test environment of the integration-hub service, layering environment-specific patches onto the base Kubernetes manifests. It scales the Deployment to 2 replicas with moderate resource limits and constrains the HorizontalPodAutoscaler to a 2–5 pod range suitable for test workloads. This overlay is isolated in the module graph and is consumed directly by Kustomize/CD tooling rather than other code modules.

## Public surface

- `kustomization.yaml`
- `deployment-patch.yaml`
- `hpa-patch.yaml`

## Collaborators

- `k8s base resources (integration-hub Deployment and HPA)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/overlays/test/deployment-patch.yaml` | Defines a Kustomize patch for the integration-hub Deployment in the test environment, configuring… | `Deployment patch for integration-hub` |
| `k8s/overlays/test/hpa-patch.yaml` | Provides Kustomize patch configuration for the HorizontalPodAutoscaler in the test environment, o… | `HorizontalPodAutoscaler patch configuration` |
| `k8s/overlays/test/kustomization.yaml` | Defines a Kustomize overlay configuration for the test environment that applies patches to base K… | `Kustomize configuration` |

---

See also: [Modules index](index.md) — every module in this run.

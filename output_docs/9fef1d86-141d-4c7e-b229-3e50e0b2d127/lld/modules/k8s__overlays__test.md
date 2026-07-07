# Module — `k8s/overlays/test` (LLD)

The `k8s/overlays/test` module supplies the Kustomize overlay that tailors the integration-hub Deployment and HorizontalPodAutoscaler for the test environment, patching base manifests with two replicas and resource limits appropriate for pre-production validation. Its public surface—`kustomization.yaml`, `deployment-patch.yaml`, and `hpa-patch.yaml`—declares the transformation but defines no programmatic API; fan-in and fan-out are both zero because deployment orchestrators (Kustomize, CD pipelines) consume these declarative artifacts outside the module graph.

The overlay composes a single collaborator: the integration-hub base resources from the sibling `k8s/base` directory. It constrains the HPA to a 2–5 pod range, balancing test fidelity with cluster cost. Because no module depends on this overlay and it depends on no other module in the codebase, the configuration sits at the boundary of the system's logical architecture—an endpoint for deployment tooling rather than an internal dependency.

For the complete file listing and individual patch details, consult the **Codebase Guide** entry for `k8s/overlays/test`, which enumerates all three YAML artifacts and their specific patch semantics.

_Domain hint: `Kubernetes deployment configuration / DevOps for the integration-hub service test environment`_

## Responsibility

Provides the Kustomize overlay for the test environment of the integration-hub service, layering environment-specific patches onto the base Kubernetes manifests. It scales the Deployment to 2 replicas with moderate resource limits and constrains the HorizontalPodAutoscaler to a 2–5 pod range suitable for test workloads. This overlay is isolated in the module graph and is consumed directly by Kustomize/CD tooling rather than other code modules.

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
| `k8s/overlays/test/deployment-patch.yaml` | Defines a Kustomize patch for the integration-hub Deployment in the test environment, configuring… | `Deployment patch for integration-hub` |
| `k8s/overlays/test/hpa-patch.yaml` | Provides Kustomize patch configuration for the HorizontalPodAutoscaler in the test environment, o… | `HorizontalPodAutoscaler patch configuration` |
| `k8s/overlays/test/kustomization.yaml` | Defines a Kustomize overlay configuration for the test environment that applies patches to base K… | `Kustomize configuration` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/k8s__overlays__test.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

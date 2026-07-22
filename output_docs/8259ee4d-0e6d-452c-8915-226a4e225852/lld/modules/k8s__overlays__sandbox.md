# Module — `k8s/overlays/sandbox` (LLD)

The `k8s/overlays/sandbox` module carries Kustomize patch files that specialize the base integration-hub manifests for a constrained, non-production sandbox environment. With zero fan-in and zero fan-out, this module is a leaf overlay in the infrastructure configuration graph—it references base manifests through Kustomize's declarative merge semantics rather than through programmatic imports that the dependency crawler can trace. The module exposes two YAML patches on its public surface: `deployment-patch.yaml` scales the Deployment down to a single replica with reduced CPU and memory requests, while `hpa-patch.yaml` reconfigures the HorizontalPodAutoscaler to tolerate a 1–3 replica band with relaxed utilization thresholds suitable for sandbox load profiles.

Because Kustomize overlays live outside the runtime module dependency lattice, this module shows no collaborators in the LLD graph, yet it directly shapes the cluster state when `kubectl apply -k overlays/sandbox` runs. Engineers reviewing autoscaling behavior or resource contention in sandbox should treat these patch files as the authoritative source of replica and threshold policy, overriding any defaults inherited from the base layer. For the complete file inventory and per-file purposes, consult the **Codebase Guide** entry for `k8s/overlays/sandbox`.

_Domain hint: `Kubernetes deployment configuration / sandbox environment infrastructure`_

## Responsibility

Provides Kustomize overlay patches that customize the integration-hub Kubernetes manifests for the sandbox environment, tuning the Deployment to a single replica with reduced resource limits and constraining the HorizontalPodAutoscaler to a 1–3 replica range with tailored CPU and memory utilization targets appropriate for non-production sandbox testing.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 2 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `deployment-patch.yaml`
- `hpa-patch.yaml`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/overlays/sandbox/deployment-patch.yaml` | Provides a Kustomize patch for the integration-hub Deployment in the sandbox environment, configu… | `Deployment patch configuration for api container` |
| `k8s/overlays/sandbox/hpa-patch.yaml` | Defines a Kustomize patch for the HorizontalPodAutoscaler in the sandbox overlay, configuring int… | `HorizontalPodAutoscaler patch configuration` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/k8s__overlays__sandbox.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

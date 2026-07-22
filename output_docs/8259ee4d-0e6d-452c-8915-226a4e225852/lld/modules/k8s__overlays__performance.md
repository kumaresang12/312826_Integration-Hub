# Module — `k8s/overlays/performance` (LLD)

The `k8s/overlays/performance` directory holds Kustomize patch manifests that reconfigure the `integration-hub` deployment for performance-testing or production-like load profiles. It publishes two patch resources: a `Deployment/integration-hub (patch)` that scales to 3 replicas with 2 CPU and 4 GiB memory limits, and a `HorizontalPodAutoscaler (patch)` governing a 3–10 replica range triggered by CPU and memory utilization thresholds. Because this module is consumed by the Kustomize CLI rather than imported by application code, it exhibits zero fan-in and zero fan-out in the dependency graph—effectively a terminal declarative artifact with no programmatic collaborators.

Both patch files (`deployment-patch.yaml`, `hpa-patch.yaml`) are marked non-degraded and carry precise responsibility descriptions in the substrate. The isolation from other modules means engineers applying this overlay can reason about resource allocation and autoscaling policy in a single location, independent of base manifest changes elsewhere in `k8s/`. The trade-off is that any drift between the performance overlay and the base deployment schema will surface only at Kustomize build time, not during static analysis of the broader codebase.

For the complete file listing and individual file purposes within `k8s/overlays/performance`, refer to the corresponding entry in the Codebase Guide.

_Domain hint: `Kubernetes deployment configuration / performance tuning overlay`_

## Responsibility

Provides Kustomize overlay patches for the `integration-hub` Kubernetes deployment tuned for performance testing or production-like workloads. It scales the deployment to 3 replicas with elevated resource limits (2 CPU, 4Gi memory) and configures a HorizontalPodAutoscaler with a 3–10 replica range driven by CPU/memory utilization targets. This overlay is isolated in the dependency graph and is consumed directly by Kustomize tooling rather than by other code modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 2 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `Deployment/integration-hub (patch)`
- `HorizontalPodAutoscaler (patch)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/overlays/performance/deployment-patch.yaml` | Defines a Kustomize patch for the integration-hub deployment in the performance overlay, configur… | `Deployment patch for integration-hub` |
| `k8s/overlays/performance/hpa-patch.yaml` | Defines Kustomize patch for HorizontalPodAutoscaler configuration in the performance overlay, set… | `HorizontalPodAutoscaler` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/k8s__overlays__performance.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

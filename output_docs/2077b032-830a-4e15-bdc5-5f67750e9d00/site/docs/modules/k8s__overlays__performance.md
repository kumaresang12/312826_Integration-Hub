# Module — `k8s/overlays/performance`

_Domain hint: `Kubernetes deployment configuration / performance tuning overlay`_

## Responsibility

Provides Kustomize overlay patches for the `integration-hub` Kubernetes deployment tuned for performance testing or production-like workloads. It scales the deployment to 3 replicas with elevated resource limits (2 CPU, 4Gi memory) and configures a HorizontalPodAutoscaler with a 3–10 replica range driven by CPU/memory utilization targets. This overlay is isolated in the dependency graph and is consumed directly by Kustomize tooling rather than by other code modules.

## Public surface

- `Deployment/integration-hub (patch)`
- `HorizontalPodAutoscaler (patch)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/overlays/performance/deployment-patch.yaml` | Defines a Kustomize patch for the integration-hub deployment in the performance overlay, configur… | `Deployment patch for integration-hub` |
| `k8s/overlays/performance/hpa-patch.yaml` | Defines Kustomize patch for HorizontalPodAutoscaler configuration in the performance overlay, set… | `HorizontalPodAutoscaler` |

---

See also: [Modules index](index.md) — every module in this run.

# Module — `k8s/overlays/sandbox`

_Domain hint: `Kubernetes deployment configuration / sandbox environment infrastructure`_

## Responsibility

Provides Kustomize overlay patches that customize the integration-hub Kubernetes manifests for the sandbox environment, tuning the Deployment to a single replica with reduced resource limits and constraining the HorizontalPodAutoscaler to a 1–3 replica range with tailored CPU and memory utilization targets appropriate for non-production sandbox testing.

## Public surface

- `deployment-patch.yaml`
- `hpa-patch.yaml`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/overlays/sandbox/deployment-patch.yaml` | Provides a Kustomize patch for the integration-hub Deployment in the sandbox environment, configu… | `Deployment patch configuration for api container` |
| `k8s/overlays/sandbox/hpa-patch.yaml` | Defines a Kustomize patch for the HorizontalPodAutoscaler in the sandbox overlay, configuring int… | `HorizontalPodAutoscaler patch configuration` |

---

See also: [Modules index](index.md) — every module in this run.

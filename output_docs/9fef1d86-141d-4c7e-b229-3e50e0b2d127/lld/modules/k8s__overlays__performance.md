# Module — `k8s/overlays/performance` (LLD)

The `k8s/overlays/performance` module assembles a production-ready Kustomize overlay for the integration-hub service, composing three declarative patches—`deployment-patch.yaml`, `hpa-patch.yaml`, and `pdb-patch.yaml`—atop the `k8s/base` collaborator. Its responsibility is to tune the base manifests for high-throughput workloads: it scales the deployment to three replicas with elevated resource limits, defines a HorizontalPodAutoscaler that enforces 3–10 replica bounds driven by CPU and memory utilization targets, and installs a PodDisruptionBudget to preserve availability during voluntary node drains or upgrades. The module carries zero fan-in and zero fan-out within the code dependency graph because it is consumed directly by `kubectl apply -k` or cluster CI pipelines rather than imported by other modules.

All four files in the public surface are YAML manifests; the module exposes no programmatic symbols and depends on no other application modules. The `kustomization.yaml` entry point references `../../base` as its resource base, ensuring the overlay remains a thin delta rather than a full manifest duplication. Because this module is a leaf in the deployment topology and self-contained in its collaborator set, changes to resource requests or autoscaling thresholds can be reviewed and applied without ripple effects into the runtime codebase.

For the complete file manifest and per-file purpose annotations, consult the **Codebase Guide** entry for `k8s/overlays/performance`.

_Domain hint: `Kubernetes deployment / infrastructure-as-code for the integration-hub service`_

## Responsibility

Provides a Kustomize overlay for performance/production-tier deployment of the `integration-hub` service, layering environment-specific patches on top of the base Kubernetes manifests. It scales the deployment to 3 replicas with elevated CPU/memory limits, configures a HorizontalPodAutoscaler with 3-10 replica bounds and utilization targets, and enforces a PodDisruptionBudget to maintain availability during voluntary disruptions. This overlay is self-contained (no inter-module dependencies in the graph) and is consumed directly by `kubectl`/`kustomize` tooling rather than other code modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 4 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `kustomization.yaml`
- `deployment-patch.yaml`
- `hpa-patch.yaml`
- `pdb-patch.yaml`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/overlays/performance/deployment-patch.yaml` | Defines a Kustomize patch for the integration-hub deployment in the performance overlay, configur… | `Deployment patch for integration-hub` |
| `k8s/overlays/performance/hpa-patch.yaml` | Defines Kustomize patch for HorizontalPodAutoscaler configuration in the performance overlay, set… | `HorizontalPodAutoscaler` |
| `k8s/overlays/performance/kustomization.yaml` | Defines a Kustomize overlay configuration for the production environment. It references base Kube… | `production Kustomize overlay configuration` |
| `k8s/overlays/performance/pdb-patch.yaml` | Defines a PodDisruptionBudget configuration for the performance overlay environment, ensuring a m… | `PodDisruptionBudget resource configuration` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/k8s__overlays__performance.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

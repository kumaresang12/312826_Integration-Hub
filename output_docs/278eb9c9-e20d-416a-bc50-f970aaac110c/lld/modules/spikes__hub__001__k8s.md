# Module — `spikes/HUB-001/k8s` (LLD)

The `spikes/HUB-001/k8s` module supplies Kubernetes deployment manifests for a multi-tenant Temporal worker topology, defining three separate `Deployment` resources (`acme-worker-deployment`, `contoso-worker-deployment`, `default-worker-deployment`) that each poll a tenant-specific task queue. This is a pure infrastructure artifact—fan-in and fan-out are both zero because it carries no code-level dependencies or consumers within the repository. The collaborators listed (`temporal-service`, `worker-container-image`) represent runtime dependencies at the cluster level rather than import-time couplings.

The public surface consists solely of the three deployment resource names, exposing no programmatic API or shared library interface. Engineers reviewing this module should treat it as a deployment-time composition root: it wires together container images and external orchestration services but does not participate in the static module graph. The single YAML file (`worker-deployment.yaml`) colocates all three tenant configurations, which may complicate selective rollouts if per-tenant deployment cadences diverge.

For the complete file listing and additional context, consult the **Codebase Guide** entry for `spikes/HUB-001/k8s`.

_Domain hint: `Multi-tenant workflow orchestration infrastructure (Temporal on Kubernetes)`_

## Responsibility

Provides Kubernetes deployment manifests for running Temporal workers in a multi-tenant configuration. Defines three separate `Deployment` resources (`acme-worker-deployment`, `contoso-worker-deployment`, `default-worker-deployment`) that spawn tenant-scoped worker instances, each polling its own task queue. This module is an isolated infrastructure/deployment artifact with no code-level dependencies on other modules in the repo.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 3 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `acme-worker-deployment`
- `contoso-worker-deployment`
- `default-worker-deployment`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/k8s/worker-deployment.yaml` | Defines Kubernetes Deployment configurations for Temporal worker instances across three tenant na… | `acme-worker-deployment`, `contoso-worker-deployment`, `default-worker-deployment` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__k8s.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

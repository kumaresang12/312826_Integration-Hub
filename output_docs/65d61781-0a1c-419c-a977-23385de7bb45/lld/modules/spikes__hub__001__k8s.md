# Module — `spikes/HUB-001/k8s` (LLD)

The `spikes/HUB-001/k8s` module holds the Kubernetes deployment surface for a multi-tenant Temporal worker fleet, exporting three distinct worker deployments: `temporal-worker-acme`, `temporal-worker-contoso`, and `temporal-worker-default`. Each deployment runs the same Python worker image (`app.services.temporal_worker`) but operates against an isolated Temporal namespace, sharing connections to the upstream Temporal cluster and MCP services. Because this module contains only YAML manifests (`worker-deployment.yaml`), it exhibits zero code-level fan-in and fan-out—no Python module imports it, and it imports none—making it a pure infrastructure leaf in the dependency graph.

This isolation is typical for declarative configuration but means coupling to `app.services.temporal_worker` is implicit, expressed through container image references rather than Python imports. Operators need to understand that the three deployments form a logical unit: changes to worker behavior require coordinated image builds and rollouts across all tenants. The substrate reveals no degraded files, so the manifests remain parseable and well-formed. For a detailed view of the single YAML file and its role in the spike, consult the **Codebase Guide** entry for `spikes/HUB-001/k8s`.

_Domain hint: `Multi-tenant Temporal workflow orchestration infrastructure`_

## Responsibility

Provides Kubernetes deployment manifests for the HUB-001 spike, defining three per-tenant Temporal worker deployments (`temporal-worker-acme`, `temporal-worker-contoso`, `temporal-worker-default`) that each run the Python worker module against isolated Temporal namespaces while sharing connections to the Temporal cluster and MCP services. As an isolated infrastructure module with no code-level fan-in/out, it serves as the deployment surface for operating the multi-tenant worker fleet in-cluster.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 3 symbol(s) |
| Collaborators | 3 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `temporal-worker-acme`
- `temporal-worker-contoso`
- `temporal-worker-default`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/k8s/worker-deployment.yaml` | Kubernetes deployment manifest that defines three separate Temporal worker deployments for a mult… | `temporal-worker-acme deployment`, `temporal-worker-contoso deployment`, `temporal-worker-default deployment` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__k8s.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

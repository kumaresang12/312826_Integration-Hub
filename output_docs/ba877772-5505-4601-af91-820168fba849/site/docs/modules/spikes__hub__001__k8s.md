# Module — `spikes/HUB-001/k8s`

_Domain hint: `Multi-tenant Temporal workflow orchestration infrastructure`_

## Responsibility

Provides Kubernetes deployment manifests for the HUB-001 spike, defining three per-tenant Temporal worker deployments (`temporal-worker-acme`, `temporal-worker-contoso`, `temporal-worker-default`) that each run the Python worker module against isolated Temporal namespaces while sharing connections to the Temporal cluster and MCP services. As an isolated infrastructure module with no code-level fan-in/out, it serves as the deployment surface for operating the multi-tenant worker fleet in-cluster.

## Public surface

- `temporal-worker-acme`
- `temporal-worker-contoso`
- `temporal-worker-default`

## Collaborators

- `app.services.temporal_worker`
- `Temporal cluster`
- `MCP services`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/k8s/worker-deployment.yaml` | Kubernetes deployment manifest that defines three separate Temporal worker deployments for a mult… | `temporal-worker-acme deployment`, `temporal-worker-contoso deployment`, `temporal-worker-default deployment` |

---

See also: [Modules index](index.md) — every module in this run.

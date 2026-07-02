# Module — `spikes/HUB-001/helm`

_Domain hint: `Workflow orchestration infrastructure (Temporal deployment configuration)`_

## Responsibility

Provides Helm chart values configuration for deploying a Temporal server with Cassandra as the persistence backend as part of the HUB-001 spike. Defines server resource allocations, Cassandra persistence settings, multi-tenant namespace initialization, and enables/exposes the Temporal UI. This is an isolated infrastructure/deployment configuration module with no code-level fan-in or fan-out.

## Public surface

- `temporal-values.yaml`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/helm/temporal-values.yaml` | This Helm chart values file configures a Temporal server deployment with Cassandra as the persist… | — |

---

See also: [Modules index](index.md) — every module in this run.

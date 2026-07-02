# Module — `spikes/HUB-001/helm`

_Domain hint: `Infrastructure / deployment configuration for workflow orchestration`_

## Responsibility

Provides Helm chart values configuration for deploying a Temporal workflow engine instance backed by Cassandra persistence, including UI setup and multi-tenant namespace configuration. This is an isolated infrastructure/deployment module scoped to the HUB-001 spike, intended to be consumed by Helm at deploy time rather than by other code modules.

## Public surface

- `temporal-values.yaml`

## Collaborators

- `temporal`
- `cassandra`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/helm/temporal-values.yaml` | Helm chart values configuration for deploying Temporal workflow engine with Cassandra as the pers… | — |

---

See also: [Modules index](index.md) — every module in this run.

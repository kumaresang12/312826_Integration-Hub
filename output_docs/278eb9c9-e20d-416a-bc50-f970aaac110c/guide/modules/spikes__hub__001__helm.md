# Module — `spikes/HUB-001/helm`

_Domain hint: `Infrastructure / deployment configuration for Temporal workflow orchestration`_

## Responsibility

Provides Helm chart configuration values for deploying the Temporal workflow engine as part of the HUB-001 spike, wiring together Cassandra persistence, the Temporal UI, and multi-tenant namespace setup. This is an isolated deployment/infrastructure module with no code-level fan-in or fan-out inside the repo.

## Public surface

- `temporal-values.yaml`

## Collaborators

- `cassandra`
- `temporal-ui`
- `temporal-server`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/helm/temporal-values.yaml` | Defines Helm chart configuration values for deploying Temporal workflow engine with Cassandra as… | — |

---

See also: [Modules index](index.md) — every module in this run.

# Module — `spikes/HUB-001/helm`

_Domain hint: `Infrastructure / deployment configuration for a workflow orchestration hub`_

## Responsibility

Provides Helm chart values (`temporal-values.yaml`) for deploying a Temporal server with Cassandra persistence and the Temporal UI, defining multi-tenant namespaces for development, staging, and production environments as part of the HUB-001 spike. This module is isolated with no code-level dependents; it is consumed by Helm tooling at deploy time rather than by other modules in the repository.

## Public surface

- `temporal-values.yaml`

## Collaborators

- `Temporal`
- `Temporal UI`
- `Cassandra`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/helm/temporal-values.yaml` | Helm chart values file for configuring a Temporal server deployment with Cassandra as the persist… | — |

---

See also: [Modules index](index.md) — every module in this run.

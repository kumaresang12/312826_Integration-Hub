# Module — `spikes/HUB-001/helm`

_Domain hint: `Infrastructure / workflow orchestration deployment (Temporal on Kubernetes)`_

## Responsibility

Provides Helm chart configuration values for deploying a Temporal server with Cassandra persistence in a local development spike environment (HUB-001), including UI, schema setup jobs, and multi-tenant namespace configuration. This module is an isolated deployment/infrastructure artifact with no code-level dependencies on other modules in the repository.

## Public surface

- `temporal-values.yaml`

## Collaborators

- `temporal-helm-chart`
- `cassandra`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/helm/temporal-values.yaml` | Provides Helm chart configuration values for deploying a Temporal server instance with Cassandra… | — |

---

See also: [Modules index](index.md) — every module in this run.

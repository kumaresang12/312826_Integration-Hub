# Module — `spikes/HUB-001/helm`

_Domain hint: `Infrastructure/deployment configuration for workflow orchestration (Temporal)`_

## Responsibility

Provides Helm chart configuration values for deploying a Temporal server instance to Kubernetes as part of the HUB-001 spike, specifying Cassandra as the persistence backend, enabling the Temporal UI, and configuring multi-tenant namespace settings. This module is an isolated deployment configuration artifact with no code-level dependencies on other modules in the repository.

## Public surface

- `temporal-values.yaml`

## Collaborators

- `temporal-helm-chart`
- `cassandra`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/helm/temporal-values.yaml` | Provides Helm chart configuration values for deploying a Temporal server instance in Kubernetes,… | — |

---

See also: [Modules index](index.md) — every module in this run.

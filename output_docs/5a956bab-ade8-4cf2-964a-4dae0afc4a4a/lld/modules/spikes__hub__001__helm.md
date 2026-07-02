# Module — `spikes/HUB-001/helm` (LLD)

The `spikes/HUB-001/helm` module is an isolated deployment configuration artifact responsible for Temporal server provisioning within the HUB-001 spike. It carries zero fan-in and zero fan-out because its sole public surface—`temporal-values.yaml`—is consumed by a Helm CLI invocation rather than by other modules in the codebase. This makes it a true leaf module in the dependency graph, though one that sits outside the runtime composition entirely.

The configuration declares Cassandra as the persistence backend, allocates server resources, initializes multi-tenant namespaces, and exposes the Temporal UI. Because the file is declarative YAML rather than executable code, it has no collaborators and no modules depend on it programmatically. Any engineer reviewing changes here should treat it as infrastructure-as-code: version-controlled configuration that shapes the runtime environment but does not participate in the application's module lattice.

For the complete file inventory and detailed purpose annotations, consult the Codebase Guide entry for `spikes/HUB-001/helm`.

_Domain hint: `Workflow orchestration infrastructure (Temporal deployment configuration)`_

## Responsibility

Provides Helm chart values configuration for deploying a Temporal server with Cassandra as the persistence backend as part of the HUB-001 spike. Defines server resource allocations, Cassandra persistence settings, multi-tenant namespace initialization, and enables/exposes the Temporal UI. This is an isolated infrastructure/deployment configuration module with no code-level fan-in or fan-out.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 1 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `temporal-values.yaml`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/helm/temporal-values.yaml` | This Helm chart values file configures a Temporal server deployment with Cassandra as the persist… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__helm.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

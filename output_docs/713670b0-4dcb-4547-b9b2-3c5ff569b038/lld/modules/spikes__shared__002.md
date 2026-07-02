# Module — `spikes/SHARED-002` (LLD)

The `spikes/SHARED-002` directory functions as a composition root for local development infrastructure, declaring a Docker Compose orchestration that provisions seven external collaborators: `postgres`, `redis`, `kafka`, `temporal`, `vector-store`, `opa`, and `keycloak`. Its responsibility is narrowly scoped to environment bootstrapping—no application logic resides here, only the declarative service topology needed to stand up a complete microservices stack on a developer workstation. With zero fan-in and zero fan-out at the module level, this directory sits outside the dependency graph, serving purely as a DevOps artifact rather than a code module consumed by other parts of the system.

The public surface consists of `docker-compose.yml` and `README.md`, both non-code assets that codify infrastructure-as-configuration. Because this is a spike directory, its isolation is intentional: no modules depend on it, and it depends on no modules, reflecting its role as an experimental or reference implementation detached from production module boundaries. Readers seeking to replicate the local environment will find the orchestration contract in the YAML and setup instructions in the README, but should not expect programmatic import paths or exported symbols.

For the complete file inventory and per-file purpose statements, consult the **Codebase Guide** entry for `spikes/SHARED-002`.

_Domain hint: `Local development infrastructure / DevOps orchestration for a microservices platform`_

## Responsibility

Provides the local development infrastructure for the SHARED-002 spike by declaring a Docker Compose-based microservices stack. It serves as an isolated environment blueprint documenting and provisioning the supporting services (hub, memory, database, cache, messaging, workflow, vector store, policy, auth) needed for developers to run the system locally.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 2 symbol(s) |
| Collaborators | 7 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `docker-compose.yml`
- `README.md`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/README.md` | This README file documents the setup and architecture of a local development environment using Do… | — |
| `spikes/SHARED-002/docker-compose.yml` | Defines a Docker Compose configuration for local development that orchestrates a complete microse… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

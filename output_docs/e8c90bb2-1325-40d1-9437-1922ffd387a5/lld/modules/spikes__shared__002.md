# Module — `spikes/SHARED-002` (LLD)

The `spikes/SHARED-002` module carries the responsibility of standing up a complete local development environment for integrated testing and prototyping. It declares a single public artifact — `docker-compose.yml` — which orchestrates the Hub and Memory services alongside their backing stores (PostgreSQL, Redis, Kafka, Temporal, Qdrant) and policy enforcement layers (OPA, Keycloak). Both fan-in and fan-out are zero: no production modules import symbols or depend on this directory, positioning it as pure scaffolding outside the runtime dependency graph.

The isolation is intentional. Developers can spin up the full stack locally without coupling this spike to the codebase's layered architecture or risking accidental imports into shipping code. The compose file defines networking, volumes, and startup dependencies so that the orchestration remains declarative and reproducible. Because the module has no dependent modules, it imposes no maintenance burden on core platform logic; changes here remain confined to developer experience improvements.

For the complete file listing and per-file purpose statements — including the `README.md` that documents environment setup and usage patterns — refer to the **Codebase Guide** entry for `spikes/SHARED-002`.

_Domain hint: `Developer tooling / local environment orchestration`_

## Responsibility

Provides a self-contained local development environment spike (SHARED-002) that orchestrates the full application stack via Docker Compose. It stands up the Hub and Memory services alongside supporting infrastructure — PostgreSQL, Redis, Kafka, Temporal, Qdrant, OPA, and Keycloak — configuring networking, volumes, and inter-service dependencies so developers can run integrated workflows locally. This module is isolated in the dependency graph, functioning as tooling/scaffolding rather than production code consumed by other modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 1 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `docker-compose.yml`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/README.md` | This README file documents the Local Development Environment Spike (SHARED-002), providing compre… | — |
| `spikes/SHARED-002/docker-compose.yml` | Orchestrates a complete local development environment using Docker Compose, defining services for… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

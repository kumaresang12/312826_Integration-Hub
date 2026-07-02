# Module — `spikes/SHARED-002` (LLD)

The `spikes/SHARED-002` directory holds a Docker Compose–based prototype for a complete local development infrastructure, orchestrating nine services: hub, memory, postgres, redis, kafka, temporal (with its UI), qdrant (vector store), opa, and keycloak. This module carries zero fan-in and zero fan-out—it exists as a self-contained reference spike with no importable code surface, meaning no other module depends on it and it depends on no other module. Its public surface is the single `docker-compose.yml` file listing those service definitions, intended to accelerate onboarding and integration testing by providing turnkey backing services.

Because this is a spike rather than production infrastructure, it sits outside the main dependency graph and layering constraints. Engineers reviewing this module should treat it as documentation and a working example rather than a reusable component; any team seeking to adopt or evolve the stack will need to lift and adapt the compose definitions into a proper orchestration layer. The isolation makes it easy to experiment with service topologies without coupling to application logic, but also means changes here won't automatically propagate to environments that rely on similar service sets.

Refer to the **Codebase Guide** entry for `spikes/SHARED-002` to see the full file manifest, which includes the README and the compose configuration itself.

_Domain hint: `Developer tooling / local infrastructure orchestration`_

## Responsibility

Contains the SHARED-002 spike that prototypes a local development environment setup using Docker Compose. It provisions a multi-service infrastructure stack (Hub, Memory, PostgreSQL, Redis, Kafka, Temporal + Temporal UI, Qdrant vector store, OPA, and Keycloak) intended to support end-to-end local development and testing of the broader application. This module is isolated with no in-repo dependencies and serves as reference/spike documentation and configuration rather than importable code.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 1 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `docker-compose.yml services: hub, memory, postgres, redis, kafka, temporal, temporal-ui, vector-store (qdrant), opa, keycloak`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/README.md` | This README file documents the SHARED-002 spike for setting up a local development environment. I… | — |
| `spikes/SHARED-002/docker-compose.yml` | Docker Compose configuration file that orchestrates a complete local development stack with multi… | `hub`, `memory`, `postgres`, … (+7) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

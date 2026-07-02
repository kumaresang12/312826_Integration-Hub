# Module — `spikes/SHARED-002` (LLD)

The `spikes/SHARED-002` module delivers a complete local development environment through Docker Compose, orchestrating eleven services—PostgreSQL, Redis, Kafka, Temporal, Qdrant, MinIO, Mailpit, OPA, Keycloak, plus the `hub` and `memory` application containers—with explicit networking, volume mounts, and startup dependencies. This is a leaf module in the strictest sense: both fan-in and fan-out are zero because it exists as infrastructure tooling rather than importable code, meaning no other module depends on it and it depends on no other module at the code level. Its public surface consists solely of `docker-compose.yml` and `README.md`, making it a turnkey developer onboarding artifact that lives outside the runtime dependency graph.

Because this spike is isolated from the module hierarchy, it carries no risk of coupling or layering violations; engineers can modify the service topology, environment variables, or port mappings without triggering cascading changes elsewhere in the codebase. The compose file defines inter-service wait conditions (e.g., `hub` depends on Kafka, Temporal, and Keycloak being healthy) to ensure a deterministic startup sequence, while the README provides context on why this particular set of backing services was chosen for the SHARED-002 experiment.

For the complete file listing and implementation details, consult the Codebase Guide entry for `spikes/SHARED-002`.

_Domain hint: `Developer infrastructure / local environment tooling`_

## Responsibility

Provides the SHARED-002 spike that defines a local development environment via Docker Compose, orchestrating supporting infrastructure services (PostgreSQL, Redis, MinIO/Mailpit per the README; Kafka, Temporal, Qdrant, OPA, Keycloak plus the `hub` and `memory` application services per the compose file) with networking, volumes, and inter-service dependencies for developer setup. It is an isolated module with no code-level fan-in or fan-out, serving as infrastructure tooling rather than an importable component.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 2 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `docker-compose.yml`
- `README.md`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/README.md` | This README documents the SHARED-002 spike, which establishes a local development environment usi… | — |
| `spikes/SHARED-002/docker-compose.yml` | Defines a Docker Compose configuration for orchestrating a local development environment with mic… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

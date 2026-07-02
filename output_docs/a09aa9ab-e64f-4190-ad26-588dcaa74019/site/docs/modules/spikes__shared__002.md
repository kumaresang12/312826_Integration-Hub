# Module — `spikes/SHARED-002`

_Domain hint: `Developer infrastructure / local environment tooling`_

## Responsibility

Provides the SHARED-002 spike that defines a local development environment via Docker Compose, orchestrating supporting infrastructure services (PostgreSQL, Redis, MinIO/Mailpit per the README; Kafka, Temporal, Qdrant, OPA, Keycloak plus the `hub` and `memory` application services per the compose file) with networking, volumes, and inter-service dependencies for developer setup. It is an isolated module with no code-level fan-in or fan-out, serving as infrastructure tooling rather than an importable component.

## Public surface

- `docker-compose.yml`
- `README.md`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/README.md` | This README documents the SHARED-002 spike, which establishes a local development environment usi… | — |
| `spikes/SHARED-002/docker-compose.yml` | Defines a Docker Compose configuration for orchestrating a local development environment with mic… | — |

---

See also: [Modules index](index.md) — every module in this run.

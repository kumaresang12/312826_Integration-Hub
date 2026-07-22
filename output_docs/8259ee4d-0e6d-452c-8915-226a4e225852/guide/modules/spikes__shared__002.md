# Module — `spikes/SHARED-002`

_Domain hint: `Developer tooling / local environment orchestration`_

## Responsibility

Provides a self-contained local development environment spike (SHARED-002) that orchestrates the full application stack via Docker Compose. It stands up the Hub and Memory services alongside supporting infrastructure — PostgreSQL, Redis, Kafka, Temporal, Qdrant, OPA, and Keycloak — configuring networking, volumes, and inter-service dependencies so developers can run integrated workflows locally. This module is isolated in the dependency graph, functioning as tooling/scaffolding rather than production code consumed by other modules.

## Public surface

- `docker-compose.yml`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/README.md` | This README file documents the Local Development Environment Spike (SHARED-002), providing compre… | — |
| `spikes/SHARED-002/docker-compose.yml` | Orchestrates a complete local development environment using Docker Compose, defining services for… | — |

---

See also: [Modules index](index.md) — every module in this run.

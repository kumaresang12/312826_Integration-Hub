# Module — `spikes/SHARED-002`

_Domain hint: `Developer tooling / local infrastructure orchestration`_

## Responsibility

Contains the SHARED-002 spike that prototypes a local development environment setup using Docker Compose. It provisions a multi-service infrastructure stack (Hub, Memory, PostgreSQL, Redis, Kafka, Temporal + Temporal UI, Qdrant vector store, OPA, and Keycloak) intended to support end-to-end local development and testing of the broader application. This module is isolated with no in-repo dependencies and serves as reference/spike documentation and configuration rather than importable code.

## Public surface

- `docker-compose.yml services: hub, memory, postgres, redis, kafka, temporal, temporal-ui, vector-store (qdrant), opa, keycloak`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/README.md` | This README file documents the SHARED-002 spike for setting up a local development environment. I… | — |
| `spikes/SHARED-002/docker-compose.yml` | Docker Compose configuration file that orchestrates a complete local development stack with multi… | `hub`, `memory`, `postgres`, … (+7) |

---

See also: [Modules index](index.md) — every module in this run.

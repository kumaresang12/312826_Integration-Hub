# Module — `spikes/SHARED-002`

_Domain hint: `developer tooling / local infrastructure setup for a distributed services spike`_

## Responsibility

Provides a self-contained local development environment for the SHARED-002 spike, orchestrating a full stack of backend infrastructure via Docker Compose (Kafka, Postgres, Redis, Qdrant, Temporal, OPA, Keycloak) alongside custom `hub` and `memory` services, with README documentation guiding developer setup and workflow. As an isolated module with no code-level fan-in or fan-out, it functions as a standalone environment scaffold rather than a consumed dependency.

## Public surface

- `docker-compose.yml`
- `hub`
- `memory`
- `postgres`
- `redis`
- `kafka`
- `temporal`
- `qdrant`
- `opa`
- `keycloak`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/README.md` | Documents the local development environment setup for SHARED-002, including service architecture,… | — |
| `spikes/SHARED-002/docker-compose.yml` | Defines a Docker Compose configuration that orchestrates a complete local development infrastruct… | `hub`, `memory`, `postgres`, … (+6) |

---

See also: [Modules index](index.md) — every module in this run.

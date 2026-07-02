# Module — `spikes/SHARED-002`

_Domain hint: `Local development infrastructure / DevOps orchestration for a microservices platform`_

## Responsibility

Provides the local development infrastructure for the SHARED-002 spike by declaring a Docker Compose-based microservices stack. It serves as an isolated environment blueprint documenting and provisioning the supporting services (hub, memory, database, cache, messaging, workflow, vector store, policy, auth) needed for developers to run the system locally.

## Public surface

- `docker-compose.yml`
- `README.md`

## Collaborators

- `postgres`
- `redis`
- `kafka`
- `temporal`
- `vector-store`
- `opa`
- `keycloak`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/README.md` | This README file documents the setup and architecture of a local development environment using Do… | — |
| `spikes/SHARED-002/docker-compose.yml` | Defines a Docker Compose configuration for local development that orchestrates a complete microse… | — |

---

See also: [Modules index](index.md) — every module in this run.

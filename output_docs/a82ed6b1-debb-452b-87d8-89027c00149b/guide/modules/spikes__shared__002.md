# Module — `spikes/SHARED-002`

_Domain hint: `Developer tooling / local development infrastructure`_

## Responsibility

Provides a self-contained local development environment spike (SHARED-002/SHARED-004) that stands up the full application stack via Docker Compose, including the `hub` and `memory` application services alongside supporting infrastructure (`postgres`, `redis`, `kafka`, `temporal`, `temporal-ui`, `vector-store`, `opa`, `keycloak`). Documented via README to enable developers to run the entire system locally with hot reload. This is an isolated module with no code-level dependencies on or from other modules in the graph.

## Public surface

- `docker-compose.yml`
- `hub`
- `memory`
- `postgres`
- `redis`
- `kafka`
- `temporal`
- `temporal-ui`
- `vector-store`
- `opa`
- `keycloak`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/README.md` | This README provides comprehensive documentation for the Local Development Environment Spike (SHA… | — |
| `spikes/SHARED-002/docker-compose.yml` | Docker Compose configuration file that orchestrates the complete local development environment st… | `hub`, `memory`, `postgres`, … (+7) |

---

See also: [Modules index](index.md) — every module in this run.

# Module — `spikes/SHARED-002` (LLD)

The `spikes/SHARED-002` module delivers a self-contained local development environment that orchestrates the entire application stack through Docker Compose, standing up the `hub` and `memory` services alongside nine infrastructure dependencies: `postgres`, `redis`, `kafka`, `temporal`, `temporal-ui`, `vector-store`, `opa`, and `keycloak`. With zero fan-in and zero fan-out, this is a true leaf module—an isolated developer-facing tool that neither exports code to other modules nor imports from them. Its public surface consists solely of the `docker-compose.yml` configuration and the service names it defines, making it a pure infrastructure provisioning artifact rather than a library or component in the runtime dependency graph.

This isolation is intentional: the spike exists to let engineers spin up the full system locally with hot reload, documented in the accompanying README. Because it sits outside the codebase's module-to-module collaboration network, changes here won't ripple through compile-time or runtime dependencies—though modifications to service topology or port bindings will affect any developer relying on the environment. The two-file structure (README and compose file) keeps the surface minimal and the purpose narrowly scoped to orchestration.

For the complete file listing and deeper context on how this spike relates to SHARED-004 and the broader local development strategy, see the **Codebase Guide** entry for `spikes/SHARED-002`.

_Domain hint: `Developer tooling / local development infrastructure`_

## Responsibility

Provides a self-contained local development environment spike (SHARED-002/SHARED-004) that stands up the full application stack via Docker Compose, including the `hub` and `memory` application services alongside supporting infrastructure (`postgres`, `redis`, `kafka`, `temporal`, `temporal-ui`, `vector-store`, `opa`, `keycloak`). Documented via README to enable developers to run the entire system locally with hot reload. This is an isolated module with no code-level dependencies on or from other modules in the graph.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 11 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

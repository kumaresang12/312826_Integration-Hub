# Module — `spikes/SHARED-002` (LLD)

The `spikes/SHARED-002` module delivers a self-contained Docker Compose environment orchestrating nine third-party services—`postgres`, `redis`, `kafka`, `temporal`, `qdrant`, `opa`, and `keycloak`—alongside two custom containers, `hub` and `memory`. With zero fan-in and zero fan-out, this module sits entirely outside the codebase's dependency graph; no other module imports from it, and it imports nothing. Its public surface consists of the `docker-compose.yml` file and the ten named service definitions, making it a pure infrastructure scaffold for local experimentation rather than a consumed code dependency.

Because this is a spike module, the absence of collaborators is intentional: developers run `docker-compose up` to provision the stack, then develop against the exposed ports from outside this module's boundary. The two-file footprint—`docker-compose.yml` and `README.md`—keeps setup documentation co-located with the service definitions, reducing friction when onboarding to the spike's architectural assumptions. The module does not expose classes, functions, or packages; its "public surface" is the set of running containers reachable at `localhost`.

For the full file listing and setup instructions, consult the **Codebase Guide** entry for `spikes/SHARED-002`, which enumerates both files and links to the README's workflow steps.

_Domain hint: `developer tooling / local infrastructure setup for a distributed services spike`_

## Responsibility

Provides a self-contained local development environment for the SHARED-002 spike, orchestrating a full stack of backend infrastructure via Docker Compose (Kafka, Postgres, Redis, Qdrant, Temporal, OPA, Keycloak) alongside custom `hub` and `memory` services, with README documentation guiding developer setup and workflow. As an isolated module with no code-level fan-in or fan-out, it functions as a standalone environment scaffold rather than a consumed dependency.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 10 symbol(s) |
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
- `qdrant`
- `opa`
- `keycloak`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/README.md` | Documents the local development environment setup for SHARED-002, including service architecture,… | — |
| `spikes/SHARED-002/docker-compose.yml` | Defines a Docker Compose configuration that orchestrates a complete local development infrastruct… | `hub`, `memory`, `postgres`, … (+6) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

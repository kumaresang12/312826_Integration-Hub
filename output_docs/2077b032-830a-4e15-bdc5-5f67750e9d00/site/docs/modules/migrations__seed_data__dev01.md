# Module — `migrations/seed_data/dev01`

_Domain hint: `Database seed data / migrations for a multi-tenant AI agent platform (dev environment)`_

## Responsibility

Holds JSON seed data fixtures for the 'dev01' development environment, providing initial configuration records for AI agents (`agents.json`) and per-tenant settings (`tenant_configs.json`) such as LLM cache, MCP server endpoints, and allowed models. Consumed by migration tooling to bootstrap a dev database; the module is isolated in the import graph since it contains only static data files.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/dev01/agents.json` | Provides seed data for AI agent configurations in the 'dev01' environment. Defines multiple speci… | — |
| `migrations/seed_data/dev01/tenant_configs.json` | Provides seed configuration data for tenant 'ihtenant1' in the dev01 environment, including LLM c… | — |

---

See also: [Modules index](index.md) — every module in this run.

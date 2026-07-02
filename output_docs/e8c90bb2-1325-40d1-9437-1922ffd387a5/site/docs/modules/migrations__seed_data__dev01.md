# Module — `migrations/seed_data/dev01`

_Domain hint: `Environment seed data / configuration for multi-agent tenant platform (dev01)`_

## Responsibility

Holds JSON seed data for the dev01 development environment, providing initial configuration for agents (orchestrator, architect, implementation, testing, deployment, monitoring) and tenant setup (ihtenant1) including LLM cache, MCP server endpoints, and allowed models. This module is isolated in the dependency graph and is consumed externally by migration/seeding tooling rather than imported by other code modules.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/dev01/agents.json` | Provides seed data configuration for development environment agents, defining multiple specialize… | — |
| `migrations/seed_data/dev01/tenant_configs.json` | Provides seed configuration data for tenant 'ihtenant1' in the dev01 environment, including LLM c… | — |

---

See also: [Modules index](index.md) — every module in this run.

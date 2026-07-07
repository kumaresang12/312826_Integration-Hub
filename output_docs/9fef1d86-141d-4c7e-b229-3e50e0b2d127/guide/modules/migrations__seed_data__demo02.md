# Module — `migrations/seed_data/demo02`

_Domain hint: `Database migrations / environment seeding for a multi-tenant agentic AI platform`_

## Responsibility

Provides static JSON seed data for the demo02 environment, defining initial agent configurations (capabilities, endpoints, runtime parameters, credentials) and tenant configurations (LLM cache options, MCP server endpoints, fallback behavior, agentic mode, allowed models) used to bootstrap the system during migrations. This module is isolated with no code-level dependencies and is consumed by migration/seeding tooling at runtime.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/demo02/agents.json` | Provides seed data configuration for multiple specialized agents in the demo02 environment, defin… | — |
| `migrations/seed_data/demo02/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment. Contains tenant-specifi… | — |

---

See also: [Modules index](index.md) — every module in this run.

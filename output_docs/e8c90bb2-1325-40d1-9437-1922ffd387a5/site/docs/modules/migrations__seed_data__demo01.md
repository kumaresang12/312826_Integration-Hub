# Module — `migrations/seed_data/demo01`

_Domain hint: `Database migrations / environment bootstrap seed data for a multi-tenant agent orchestration platform`_

## Responsibility

Provides static JSON seed data for the demo01 environment, containing agent specifications (orchestrator, architect, and other specialized agents with URLs, capabilities, runtime configs, and auth settings) and tenant configurations (LLM caching, MCP server URLs, fallback agent behavior, agentic mode, and allowed AI models). This module is isolated in the dependency graph and serves as input data for database migration/seeding processes.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/demo01/agents.json` | Provides seed data configuration for demo01 environment defining agent specifications including o… | `Agent configuration data for demo01 environment` |
| `migrations/seed_data/demo01/tenant_configs.json` | Provides seed data for tenant configurations in the demo01 environment. It defines settings for L… | — |

---

See also: [Modules index](index.md) — every module in this run.

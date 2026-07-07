# Module — `migrations/seed_data/demo01`

_Domain hint: `Database migrations / environment bootstrap seed data for a multi-tenant AI agent platform`_

## Responsibility

Provides static JSON seed data for the demo01 environment, defining initial agent specifications (orchestrator, architect, and other specialized agents with URLs, capabilities, runtime configs, and auth settings) and tenant-specific configurations (LLM cache, MCP server endpoints, fallback agent behavior, agentic mode, and allowed AI models). This module is isolated in the dependency graph, serving as input data consumed by migration or bootstrap tooling to populate a demo environment.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/demo01/agents.json` | Provides seed data configuration for demo01 environment defining agent specifications including o… | `Agent configuration data for demo01 environment` |
| `migrations/seed_data/demo01/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment. Contains tenant-specifi… | — |

---

See also: [Modules index](index.md) — every module in this run.

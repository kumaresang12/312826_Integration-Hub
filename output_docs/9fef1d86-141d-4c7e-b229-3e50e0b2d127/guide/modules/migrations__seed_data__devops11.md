# Module — `migrations/seed_data/devops11`

_Domain hint: `DevOps environment provisioning / multi-tenant agent platform seed data`_

## Responsibility

Provides static JSON seed data for initializing the `devops11` environment. Contains bootstrap definitions for specialized agents (orchestrator, architect, developer, tester, ops) with their capabilities, endpoints, and runtime settings, along with tenant-level configurations covering LLM caching, MCP server endpoints, fallback agent behavior, agentic mode, and allowed AI models. This module is isolated in the dependency graph and is consumed by external migration or seeding tooling rather than importing from other modules.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/devops11/agents.json` | Provides seed data for agent configurations in the devops11 environment. Defines multiple special… | — |
| `migrations/seed_data/devops11/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment. Contains tenant-specifi… | — |

---

See also: [Modules index](index.md) — every module in this run.

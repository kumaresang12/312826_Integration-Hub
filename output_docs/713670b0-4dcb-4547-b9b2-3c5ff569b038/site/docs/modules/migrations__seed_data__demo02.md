# Module — `migrations/seed_data/demo02`

_Domain hint: `Demo/seed data for a multi-agent orchestration platform (tenant provisioning)`_

## Responsibility

Provides static JSON seed data for the 'demo02' demonstration environment, containing agent configurations (an orchestrator plus specialized research, data analysis, and content creation agents) and tenant-level settings (LiteLLM proxy, LLM cache, MCP server URLs, agent behavior). This module is isolated in the dependency graph and is consumed at migration/seeding time to bootstrap a demo tenant with a preconfigured multi-agent setup.

## Public surface

- `agents.json`
- `tenant_configs.json`
- `agent_configurations`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/demo02/agents.json` | Defines agent configurations for the demo02 demonstration environment, including an orchestrator… | `agent_configurations` |
| `migrations/seed_data/demo02/tenant_configs.json` | Provides tenant configuration data for the demo02 environment, defining LiteLLM proxy settings, L… | — |

---

See also: [Modules index](index.md) — every module in this run.

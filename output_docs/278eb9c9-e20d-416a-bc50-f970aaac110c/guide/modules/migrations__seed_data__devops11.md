# Module — `migrations/seed_data/devops11`

_Domain hint: `Database migration / seed data for multi-tenant AI agent platform (DevOps environment)`_

## Responsibility

Provides JSON seed data files for initializing the devops11 environment database, including agent configurations (capabilities, skills, runtime settings, protocols) and tenant configurations (LiteLLM proxy settings, MCP server integration, model permissions, agentic mode settings). This module is isolated with no code dependencies and serves purely as static bootstrap data consumed by migration scripts.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/devops11/agents.json` | Defines seed data for multiple AI agents in the devops11 environment. Contains configuration reco… | `agent_id`, `agent_name`, `display_name`, … (+10) |
| `migrations/seed_data/devops11/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment, defining settings such… | `tenant_id`, `tenant_name`, `litellm_proxy_url`, … (+12) |

---

See also: [Modules index](index.md) — every module in this run.

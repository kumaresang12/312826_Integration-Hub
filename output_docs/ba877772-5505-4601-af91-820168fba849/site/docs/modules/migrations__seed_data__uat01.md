# Module — `migrations/seed_data/uat01`

_Domain hint: `Multi-tenant AI agent platform configuration / UAT environment provisioning`_

## Responsibility

Contains environment-specific seed data (JSON fixtures) for the `uat01` tenant, used during database migrations to bootstrap agent definitions and tenant-level configuration. `agents.json` seeds orchestrator and specialized agent records with their capabilities, endpoints, and runtime settings, while `tenant_configs.json` seeds LiteLLM proxy settings, semantic caching parameters, MCP server endpoints, and agent execution constraints for the tenant. This module is isolated in the dependency graph and serves purely as static data consumed by migration scripts.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/uat01/agents.json` | Provides seed data for agent configurations in the uat01 environment. Defines various agent types… | — |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides seed data configuration for the uat01 tenant environment, specifying LiteLLM proxy setti… | — |

---

See also: [Modules index](index.md) — every module in this run.

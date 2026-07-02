# Module — `migrations/seed_data/uat01` (LLD)

The `migrations/seed_data/uat01` module is a leaf directory with zero fan-in and zero fan-out, holding static JSON configuration that seeding infrastructure consumes during UAT01 environment provisioning. Its public surface consists solely of `agents.json` and `tenant_configs.json`—data files rather than executable code—defining orchestrator and specialized agent configurations alongside tenant-level LiteLLM proxy endpoints, cache settings, and MCP server URLs. No collaborators appear because the module exports no symbols and imports nothing; migration tooling outside this directory reads these files declaratively.

This isolation is intentional for environment-specific seed data: changes to UAT01 agent capabilities or tenant behavior never ripple through the codebase, and the module never participates in runtime dependency graphs. The absence of degraded files confirms both JSON documents remain structurally sound and parseable. Because this is pure data with no logic, the public surface enumeration simply lists the two files themselves rather than exported functions or classes.

For the complete file inventory and provenance details, consult the Codebase Guide entry for `migrations/seed_data/uat01`.

_Domain hint: `Environment-specific database seed data for multi-agent/multi-tenant platform provisioning (UAT01)`_

## Responsibility

Provides static JSON seed data for the UAT01 environment, defining agent configurations (an orchestrator plus specialized research, data analysis, creative, and technical agents with their capabilities, endpoints, and skills) and tenant configurations (LiteLLM proxy endpoints, LLM cache settings, MCP server URLs, and agent behavior parameters). These files are consumed by migration/seeding tooling to populate the database for the UAT01 environment.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 2 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/uat01/agents.json` | Defines agent configurations for the UAT01 environment, including an orchestrator agent and multi… | — |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides tenant configuration data for the uat01 environment, defining LiteLLM proxy endpoints, L… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__uat01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

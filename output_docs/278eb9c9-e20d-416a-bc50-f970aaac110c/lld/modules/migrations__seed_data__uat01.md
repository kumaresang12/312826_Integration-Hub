# Module — `migrations/seed_data/uat01` (LLD)

The `migrations/seed_data/uat01` module holds static JSON configuration for bootstrapping the user acceptance testing environment, defining two primary artifacts: `agents.json` (which registers agent entities like Polymorphic Agent and Blueprint Architect with their capabilities, skills, and A2A protocol metadata) and `tenant_configs.json` (which specifies LiteLLM proxy endpoints, LLM caching policies, MCP server integrations, and allowed model lists). Both files sit at the module's public surface, consumed by external migration or seeding tooling rather than imported by application code at runtime.

With zero fan-in and zero fan-out, this module is a true leaf in the dependency graph—no other module reads or writes it, and it pulls in no collaborators. That isolation is deliberate: seed data should remain decoupled from business logic so environment provisioning scripts can swap configurations without recompiling or re-bundling the application. The lack of code dependencies means changes to agent definitions or tenant settings stay scoped to the data layer, reducing the blast radius when UAT requirements shift.

For the complete file manifest and domain context, see the Codebase Guide entry for `migrations/seed_data/uat01`, which enumerates both JSON artifacts and their migration-time usage patterns.

_Domain hint: `Multi-tenant AI agent platform seed data / environment provisioning`_

## Responsibility

Provides static JSON seed data for bootstrapping the `uat01` (user acceptance testing) environment. Contains initial agent registrations (e.g. Polymorphic Agent, Blueprint Architect) with their capabilities, skills, runtime settings, and A2A protocol metadata, along with tenant configuration data covering LiteLLM proxy setup, LLM caching, MCP server integration, agent behavior toggles, and allowed model lists. This module is isolated in the dependency graph and is consumed externally by migration/seeding tooling rather than by other code modules.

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
| `migrations/seed_data/uat01/agents.json` | This JSON file provides seed data for initializing agent configurations in the uat01 environment.… | `agent_id`, `agent_name`, `display_name`, … (+19) |
| `migrations/seed_data/uat01/tenant_configs.json` | This JSON file serves as seed data for tenant configurations in the uat01 environment. It defines… | `tenant_id`, `tenant_name`, `litellm_proxy_url`, … (+12) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__uat01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

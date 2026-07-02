# Module — `migrations/seed_data/demo02` (LLD)

The `migrations/seed_data/demo02` module carries static JSON fixtures for the demo02 environment, seeding both agent registrations and tenant-level configuration. Its public surface consists solely of `agents.json` and `tenant_configs.json`—data files rather than executable code—which external migration or bootstrap scripts read to populate the database. With zero fan-in and zero fan-out, this is a leaf module in the purest sense: it emits no exports that other modules import, and it depends on nothing within the codebase.

Because no code-level collaborators appear in the substrate, the module functions as an inert data artifact. The absence of dependent modules signals that consumption happens outside the module graph—typically in a deployment pipeline or runtime initializer that parses these JSON files directly. The agent seed defines entities like Polymorphic Agent and Blueprint Architect, each with capabilities and runtime settings, while the tenant config seed governs LiteLLM proxy settings, MCP server integration, fallback behavior, tool approval rules, and allowed models.

For the two files that comprise this module and their individual purposes, see the **Codebase Guide** entry for `migrations/seed_data/demo02`.

_Domain hint: `Database seed/fixture data for a multi-tenant AI agent orchestration platform (demo02 environment)`_

## Responsibility

Contains static JSON seed data for the demo02 environment, providing initial database fixtures for agent registrations (`agents.json`) and tenant configurations (`tenant_configs.json`). The agent seeds define multiple agents such as Polymorphic Agent and Blueprint Architect with their capabilities, skills, and runtime settings, while tenant configs seed LiteLLM proxy settings, LLM cache, MCP server integration, fallback/secondary agent behavior, tool approval rules, and allowed models. This module is isolated with no code-level dependencies and is consumed externally by migration or bootstrap scripts that load these fixtures into the database.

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
| `migrations/seed_data/demo02/agents.json` | Provides seed data for agent configurations in the demo02 environment. Contains JSON definitions… | `agent_id`, `agent_name`, `display_name`, … (+19) |
| `migrations/seed_data/demo02/tenant_configs.json` | Provides seed data for tenant configurations in the demo02 environment, defining settings such as… | `tenant_id`, `tenant_name`, `litellm_proxy_url`, … (+12) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__demo02.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

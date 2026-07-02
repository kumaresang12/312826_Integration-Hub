# Module — `migrations/seed_data/dev01` (LLD)

The `migrations/seed_data/dev01` module is a zero-dependency fixture directory supplying JSON files that bootstrap a multi-tenant AI agent platform's development environment. Its public surface consists of `agents.json` and `tenant_configs.json`, which together define agent personalities (Polymorphic Agent, Blueprint Architect) with skills and runtime protocols, plus tenant-level settings for LiteLLM proxy endpoints, MCP server URLs, and model permissions. With fan-in and fan-out both zero, this module acts as a leaf data source consumed by migration or bootstrap tooling but never imported by application code, ensuring the seeding logic remains isolated from runtime dependencies.

The absence of code collaborators reflects the module's static nature: the JSON files are read by external scripts rather than referenced via language-level imports, so coupling metrics stay clean. This design choice keeps fixture data versioned alongside migrations while preventing accidental runtime dependency on what should remain ephemeral seed state. Because the module declares no dependency relationships, readers navigating the codebase won't encounter this directory in typical trace paths—it surfaces only when examining database initialization or environment setup workflows.

For the two JSON files contained here and their full structure, consult the **Codebase Guide** entry for `migrations/seed_data/dev01`, which enumerates file-level purposes and schema conventions for each seed artifact.

_Domain hint: `Development environment seeding for a multi-tenant AI agent platform`_

## Responsibility

Provides JSON seed data for initializing the dev01 environment database, containing predefined agent configurations (e.g., Polymorphic Agent, Blueprint Architect) with their skills, protocols, and runtime settings, as well as tenant configuration records including LiteLLM proxy setup, LLM cache config, MCP server URLs, agentic mode settings, and model permissions. This module is isolated with no code dependencies and serves as static fixture data consumed by migration or bootstrap tooling.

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
| `migrations/seed_data/dev01/agents.json` | This file provides seed data for multiple agent configurations in the dev01 environment. It defin… | `agent_id`, `agent_name`, `display_name`, … (+19) |
| `migrations/seed_data/dev01/tenant_configs.json` | Provides seed data configuration for tenant settings in the dev01 environment. Defines tenant-spe… | `tenant_id`, `tenant_name`, `litellm_proxy_url`, … (+12) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__dev01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

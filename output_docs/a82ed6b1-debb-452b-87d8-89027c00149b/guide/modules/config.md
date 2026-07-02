# Module — `config`

_Domain hint: `Multi-tenant AI/LLM integration hub configuration`_

## Responsibility

Provides static JSON configuration and sample data used across the Integration Hub, including tenant configurations (LiteLLM proxy, caches, MCP servers, allowed models), sample agent definitions for the agent registry, per-model parameter compatibility rules for various LLM backends, context builder settings for retrieval strategies, and an example marketplace agent specification. These files serve as templates and reference configs consumed by services and spike prototypes such as `services/litellm_service/test`, `spikes/HUB-006/shim`, and the `spikes/SHARED-001` API, enforcement, metadata, and router modules for tenant setup, model routing, and testing.

## Public surface

- `sample_tenant_configs.json`
- `sample_agents.json`
- `model_config.json`
- `context_builder_config.json`
- `example_marketplace_agents.json`

## Collaborators

- `src/reinvention_ai_integration_hub/services/litellm_service/test`
- `spikes/HUB-006/shim`
- `spikes/SHARED-001/api`
- `spikes/SHARED-001/enforcement`
- `spikes/SHARED-001/metadata`
- `spikes/SHARED-001/router`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `config/README.md` | This README documents the configuration files used to load sample tenant and agent data into the… | — |
| `config/context_builder_config.json` | This file provides configuration for a context builder system that orchestrates multiple retrieva… | `enabled`, `retrieval_strategy`, `max_context_chars`, … (+5) |
| `config/example_marketplace_agents.json` | Defines a complete marketplace agent specification template for a Polymorphic Agent, including me… | `Agent specification schema`, `assetType`, `contributionType`, … (+5) |
| `config/model_config.json` | Defines per-model parameter compatibility rules for different LLM backends (Anthropic, OpenAI, Go… | — |
| `config/sample_agents.json` | Defines sample agent configurations for a multi-agent system, including orchestrators, architects… | — |
| `config/sample_tenant_configs.json` | Provides a sample tenant configuration file that demonstrates how to configure a tenant with Lite… | — |

---

See also: [Modules index](index.md) — every module in this run.

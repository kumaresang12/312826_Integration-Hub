# Module — `config`

_Domain hint: `Multi-tenant AI/LLM integration hub configuration (agent marketplace, model routing, enterprise memory)`_

## Responsibility

Central repository for static JSON configuration and documentation used across the Integration Hub. Provides sample tenant settings (`sample_tenant_configs.json`) including LiteLLM proxy endpoints, caching, MCP servers, and allowed models; sample agent definitions (`sample_agents.json`) with A2A protocol cards; marketplace agent templates (`example_marketplace_agents.json`); LLM parameter compatibility rules per provider/model family (`model_config.json`); and context retrieval settings for the Enterprise Memory system (`context_builder_config.json`). Consumed by downstream components including the LiteLLM service tests, HUB-006 shim, and SHARED-001 spikes (api, enforcement, metadata, router) to seed multi-tenant behavior, agent registrations, and model routing rules.

## Public surface

- `sample_tenant_configs.json`
- `sample_agents.json`
- `example_marketplace_agents.json`
- `model_config.json`
- `context_builder_config.json`
- `retrieval_strategy`
- `max_context_chars`
- `context_sources`
- `project_context`
- `chat_context`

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
| `config/README.md` | This README provides documentation for configuration files used to set up tenant and agent sample… | `Documentation of sample_tenant_configs.json structure`, `Documentation of sample_agents.json structure`, `Setup instructions for loading sample data`, … (+2) |
| `config/context_builder_config.json` | This configuration file defines the context builder settings for an enterprise memory system, spe… | `retrieval_strategy`, `max_context_chars`, `context_sources`, … (+2) |
| `config/example_marketplace_agents.json` | Defines a complete marketplace agent configuration template (Polymorphic Agent) with all metadata… | `Agent`, `Polymorphic Agent`, `AWS Bedrock` |
| `config/model_config.json` | Configuration file that defines parameter compatibility rules for different LLM providers and mod… | — |
| `config/sample_agents.json` | This configuration file defines sample agent profiles for the Integration Hub, specifying their m… | — |
| `config/sample_tenant_configs.json` | This is a configuration file that defines sample tenant-specific settings for a multi-tenant syst… | — |

---

See also: [Modules index](index.md) — every module in this run.

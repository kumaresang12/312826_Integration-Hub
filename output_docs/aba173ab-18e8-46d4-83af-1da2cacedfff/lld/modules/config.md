# Module — `config` (LLD)

The `config` module is a pure data dependency — a leaf module at fan-out zero — that publishes five static JSON files consumed by six dependent modules across the Integration Hub's service layer and spike prototypes. Its responsibility is to supply canonical templates and reference data: `sample_tenant_configs.json` defines tenant-level LiteLLM proxy endpoints, caches, MCP servers, and model allow-lists; `sample_agents.json` and `example_marketplace_agents.json` seed the agent registry; `model_config.json` encodes per-backend parameter compatibility rules for Anthropic, OpenAI, and other LLM providers; and `context_builder_config.json` specifies retrieval orchestration strategies. The public surface consists entirely of these five JSON files, which are imported directly by `services/litellm_service/test`, `spikes/HUB-006/shim`, and the four `spikes/SHARED-001` modules (`api`, `enforcement`, `metadata`, `router`) for tenant bootstrapping, model routing decisions, and integration test fixtures.

With fan-in of six and no module dependencies of its own, `config` anchors the bottom of the dependency graph; any change to schema or sample data ripples upward into all six collaborators. The module holds six files in total, including a `README.md` that documents the load semantics, and reports zero degraded files. Because this module has no logic and exposes raw configuration, its coupling surface is the schema contract implicit in each JSON structure; services that parse these files assume stable field names and nesting.

For the enumeration of all six files and their individual purposes, consult the **Codebase Guide** entry for `config`.

_Domain hint: `Multi-tenant AI/LLM integration hub configuration`_

## Responsibility

Provides static JSON configuration and sample data used across the Integration Hub, including tenant configurations (LiteLLM proxy, caches, MCP servers, allowed models), sample agent definitions for the agent registry, per-model parameter compatibility rules for various LLM backends, context builder settings for retrieval strategies, and an example marketplace agent specification. These files serve as templates and reference configs consumed by services and spike prototypes such as `services/litellm_service/test`, `spikes/HUB-006/shim`, and the `spikes/SHARED-001` API, enforcement, metadata, and router modules for tenant setup, model routing, and testing.

## At a glance

| Dimension | Value |
|---|---|
| Files | 6 |
| Public surface | 5 symbol(s) |
| Collaborators | 6 |
| Fan-in | 6 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `sample_tenant_configs.json`
- `sample_agents.json`
- `model_config.json`
- `context_builder_config.json`
- `example_marketplace_agents.json`

## Depended on by

_Modules that import from this one. Edits here ripple into each of them._

- [`spikes/HUB-006/shim`](./spikes__hub__006__shim.md)
- [`spikes/SHARED-001/api`](./spikes__shared__001__api.md)
- [`spikes/SHARED-001/enforcement`](./spikes__shared__001__enforcement.md)
- [`spikes/SHARED-001/metadata`](./spikes__shared__001__metadata.md)
- [`spikes/SHARED-001/router`](./spikes__shared__001__router.md)
- [`src/reinvention_ai_integration_hub/services/litellm_service/test`](./src__reinvention_ai_integration_hub__services__litellm_service__test.md)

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/config.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

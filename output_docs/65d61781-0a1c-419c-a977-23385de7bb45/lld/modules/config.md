# Module — `config` (LLD)

The `config` directory serves as the platform's static configuration repository, exporting five JSON files that parameterize tenant provisioning, model routing, agent discovery, and context assembly across the codebase. Its public surface—`model_config.json`, `sample_tenant_configs.json`, `sample_agents.json`, `example_marketplace_agents.json`, and `context_builder_config.json`—is consumed by six downstream collaborators, making it a high fan-in (6) leaf module with zero fan-out. This pure-data design keeps side-effect surfaces in the consuming modules while centralizing the declarative truth for LLM parameter-compatibility rules, LiteLLM proxy endpoints, whitelisted model lists, A2A agent cards, and retrieval-source settings.

The dependents span both production paths (`spikes/SHARED-001/api`, `spikes/SHARED-001/enforcement`, `spikes/SHARED-001/metadata`, `spikes/SHARED-001/router`, `spikes/HUB-006/shim`) and test infrastructure (`src/reinvention_ai_integration_hub/services/litellm_service/test`), meaning changes to these JSON schemas ripple widely. Because `config` has no code dependencies itself, coupling is strictly one-directional—collaborators parse and validate these files at runtime or during test setup. The absence of programmatic logic here is intentional: all interpretation, enforcement, and transformation live in the consuming modules, preserving `config` as a pure data layer.

For the complete file manifest and per-file purposes, see the **Codebase Guide** entry for `config`.

_Domain hint: `Multi-tenant AI integration hub configuration (LLM routing, agent registry, tenant provisioning)`_

## Responsibility

Central static configuration directory holding JSON files that seed and parameterize the platform: LLM model parameter-compatibility rules (`model_config.json`), tenant-level settings for LiteLLM proxy, caching, MCP endpoints and whitelisted models (`sample_tenant_configs.json`), sample agent registry entries with A2A agent cards (`sample_agents.json`), a marketplace agent catalog example (`example_marketplace_agents.json`), and context-builder retrieval/source settings (`context_builder_config.json`). These files are consumed by downstream services and spikes — notably the LiteLLM service tests, the HUB-006 shim, and the SHARED-001 api/enforcement/metadata/router components — to drive tenant provisioning, model routing behavior, agent discovery, and context assembly.

## At a glance

| Dimension | Value |
|---|---|
| Files | 6 |
| Public surface | 5 symbol(s) |
| Collaborators | 6 |
| Fan-in | 6 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `context_builder_config.json`
- `example_marketplace_agents.json`
- `model_config.json`
- `sample_agents.json`
- `sample_tenant_configs.json`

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
| `config/README.md` | This is a documentation file explaining the structure and usage of JSON configuration files for t… | — |
| `config/context_builder_config.json` | Configuration file that defines the context builder settings for a system, specifying context ret… | — |
| `config/example_marketplace_agents.json` | Provides a configuration template for marketplace agents, defining a sample 'Polymorphic Agent' e… | `Polymorphic Agent` |
| `config/model_config.json` | This configuration file defines parameter compatibility rules for different LLM model groups (Ant… | — |
| `config/sample_agents.json` | Defines sample agent configurations and metadata for a multi-agent system registry. Contains comp… | — |
| `config/sample_tenant_configs.json` | Provides sample tenant configuration data in JSON format, defining settings for LiteLLM proxy int… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/config.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

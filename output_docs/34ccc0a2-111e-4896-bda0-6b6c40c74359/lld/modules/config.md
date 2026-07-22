# Module — `config` (LLD)

The `config` module at repository root serves as a zero-dependency leaf module holding five static JSON files that bootstrap tenant identities, agent catalogs, and model routing rules across the Integration Hub. With a fan-in of six and fan-out of zero, it sits at the bottom of the dependency graph—consumed by `litellm_service/test`, the HUB-006 `shim`, and every SHARED-001 spike module (`api`, `enforcement`, `metadata`, `router`)—yet imports nothing itself. Its public surface exports `sample_tenant_configs.json` for multi-tenant seed data, `sample_agents.json` and `example_marketplace_agents.json` for agent metadata, `context_builder_config.json` for retrieval tuning, and `model_config.json` for parameter compatibility lookups that LiteLLM routing consumes.

Because this module supplies configuration rather than code, dependents read these files at initialization or test setup, coupling tightly to their schema but not to any exported symbols. The high fan-in reflects its role as a platform-wide source of truth: changes to tenant structure or model parameters ripple through all six collaborators. The absence of outbound edges confirms it carries no side-effect surface and performs no runtime logic—purely data.

For the complete file inventory and individual file purposes, consult the **Codebase Guide** entry for `config`.

_Domain hint: `Platform configuration and seed data for a multi-tenant AI agent orchestration/integration hub`_

## Responsibility

Central repository of static JSON configuration and documentation used to bootstrap and tune the Integration Hub platform. Holds sample seed data for tenants (`sample_tenant_configs.json`) and agents (`sample_agents.json`), a marketplace agent exemplar (`example_marketplace_agents.json`), the context-builder retrieval settings (`context_builder_config.json`), and per-model parameter compatibility rules for LiteLLM routing (`model_config.json`). It is consumed by downstream services and spikes — notably the `litellm_service` tests and the SHARED-001/HUB-006 spike modules (api, enforcement, metadata, router, shim) — which load these files to drive tenant setup, model routing decisions, and agent metadata catalogs.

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
- `context_builder_config.json`
- `model_config.json`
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
| `config/README.md` | Documents the structure and usage of sample JSON configuration files (sample_tenant_configs.json… | — |
| `config/context_builder_config.json` | This JSON configuration file defines settings for a context builder system, specifying retrieval… | `enabled`, `retrieval_strategy`, `max_context_chars`, … (+5) |
| `config/example_marketplace_agents.json` | Defines a comprehensive example configuration for a marketplace agent, specifying all metadata, c… | `assetType`, `contributionType`, `stepName`, … (+14) |
| `config/model_config.json` | Defines per-model parameter compatibility rules for LiteLLM routing. Specifies which parameters t… | — |
| `config/sample_agents.json` | Provides configuration data for sample AI agents (orchestrator and architect) including their cap… | — |
| `config/sample_tenant_configs.json` | Provides sample tenant-specific configuration for 'ihtenant1', defining LiteLLM proxy endpoints,… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/config.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

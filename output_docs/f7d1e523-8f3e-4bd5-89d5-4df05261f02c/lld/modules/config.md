# Module — `config` (LLD)

The `config` directory serves as a single-source-of-truth depot for static JSON seed data and LiteLLM routing rules, consumed by six downstream collaborators spanning both production services and experimental spikes. Its responsibility is to define sample tenants, sample agents, per-model parameter compatibility mappings (`model_config.json`), context-builder retrieval settings, and a reference marketplace manifest—data that bootstrap database records, validate schemas, and configure runtime routing behavior. This module exhibits zero fan-out: it depends on no other modules, making it a classic leaf in the dependency graph.

The public surface consists entirely of six JSON documents and a `README.md`, all directly imported by `src/reinvention_ai_integration_hub/services/litellm_service/test`, `spikes/HUB-006/shim`, and four SHARED-001 modules (`api`, `enforcement`, `metadata`, `router`). High fan-in—six dependents—signals that `config` is a hub for configuration contracts, yet the absence of any code exports means changes to JSON structure can silently break consumers unless schema validation lives elsewhere. No files are marked degraded, and the coupling remains structural rather than behavioral: downstream modules read but do not mutate these files at runtime.

For a file-level breakdown of all six JSON documents and their documented schemas, consult the **Codebase Guide** entry for `config`.

_Domain hint: `Multi-tenant AI agent integration hub — configuration and seed data for LLM routing, tenant provisioning, and agent marketplace`_

## Responsibility

Central repository of static JSON configuration and documentation for the Integration Hub. Holds sample seed data for tenants and agents, LiteLLM per-model parameter compatibility rules, context builder retrieval settings, and an example marketplace agent manifest. These files are consumed by downstream services and spikes — notably the `litellm_service` (for `model_config.json` routing rules), the HUB-006 shim, and multiple SHARED-001 spikes (api, enforcement, metadata, router) — to bootstrap database records, drive LLM routing behavior, and validate agent/tenant schemas.

## At a glance

| Dimension | Value |
|---|---|
| Files | 6 |
| Public surface | 6 symbol(s) |
| Collaborators | 6 |
| Fan-in | 6 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `sample_tenant_configs.json`
- `sample_agents.json`
- `model_config.json`
- `context_builder_config.json`
- `example_marketplace_agents.json`
- `README.md`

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
| `config/sample_agents.json` | This configuration file defines a registry of sample agents, each with metadata (name, descriptio… | — |
| `config/sample_tenant_configs.json` | Provides sample tenant configuration data in JSON format, defining settings for LiteLLM proxy int… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/config.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

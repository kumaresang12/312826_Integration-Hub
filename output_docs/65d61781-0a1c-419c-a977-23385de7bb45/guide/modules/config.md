# Module — `config`

_Domain hint: `Multi-tenant AI integration hub configuration (LLM routing, agent registry, tenant provisioning)`_

## Responsibility

Central static configuration directory holding JSON files that seed and parameterize the platform: LLM model parameter-compatibility rules (`model_config.json`), tenant-level settings for LiteLLM proxy, caching, MCP endpoints and whitelisted models (`sample_tenant_configs.json`), sample agent registry entries with A2A agent cards (`sample_agents.json`), a marketplace agent catalog example (`example_marketplace_agents.json`), and context-builder retrieval/source settings (`context_builder_config.json`). These files are consumed by downstream services and spikes — notably the LiteLLM service tests, the HUB-006 shim, and the SHARED-001 api/enforcement/metadata/router components — to drive tenant provisioning, model routing behavior, agent discovery, and context assembly.

## Public surface

- `context_builder_config.json`
- `example_marketplace_agents.json`
- `model_config.json`
- `sample_agents.json`
- `sample_tenant_configs.json`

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
| `config/README.md` | This is a documentation file explaining the structure and usage of JSON configuration files for t… | — |
| `config/context_builder_config.json` | Configuration file that defines the context builder settings for a system, specifying context ret… | — |
| `config/example_marketplace_agents.json` | Provides a configuration template for marketplace agents, defining a sample 'Polymorphic Agent' e… | `Polymorphic Agent` |
| `config/model_config.json` | This configuration file defines parameter compatibility rules for different LLM model groups (Ant… | — |
| `config/sample_agents.json` | Defines sample agent configurations and metadata for a multi-agent system registry. Contains comp… | — |
| `config/sample_tenant_configs.json` | Provides sample tenant configuration data in JSON format, defining settings for LiteLLM proxy int… | — |

---

See also: [Modules index](index.md) — every module in this run.

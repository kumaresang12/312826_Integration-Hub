# Module — `migrations/seed_data/demo02` (LLD)

The `migrations/seed_data/demo02` module holds static JSON payloads—`agents.json` and `tenant_configs.json`—that seed a demonstration tenant with a fully configured multi-agent orchestration setup. Its public surface consists of these two files plus an `agent_configurations` directory, consumed by migration scripts to bootstrap an orchestrator, research, data analysis, and content creation agents alongside tenant-level LiteLLM proxy endpoints and MCP server URLs. With zero fan-in and zero fan-out, this is a pure leaf module: no production code imports from it, and it imports nothing in return. The isolation is intentional—seed data lives outside runtime dependency chains—but it does mean that discovering *which* migration consumes these JSONs requires searching for file-path references rather than following import edges.

Because the module carries no executable logic, all its semantics reside in the shape and content of the JSON payloads themselves. Changes to agent capabilities, LLM cache toggles, or tenant behavior settings appear as edits to the JSON files; the module does not expose functions or classes that would make such changes type-safe or testable. For a complete file inventory and line-level attribution, see the **Codebase Guide** entry for `migrations/seed_data/demo02`.

_Domain hint: `Demo/seed data for a multi-agent orchestration platform (tenant provisioning)`_

## Responsibility

Provides static JSON seed data for the 'demo02' demonstration environment, containing agent configurations (an orchestrator plus specialized research, data analysis, and content creation agents) and tenant-level settings (LiteLLM proxy, LLM cache, MCP server URLs, agent behavior). This module is isolated in the dependency graph and is consumed at migration/seeding time to bootstrap a demo tenant with a preconfigured multi-agent setup.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 3 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `agents.json`
- `tenant_configs.json`
- `agent_configurations`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/demo02/agents.json` | Defines agent configurations for the demo02 demonstration environment, including an orchestrator… | `agent_configurations` |
| `migrations/seed_data/demo02/tenant_configs.json` | Provides tenant configuration data for the demo02 environment, defining LiteLLM proxy settings, L… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__demo02.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

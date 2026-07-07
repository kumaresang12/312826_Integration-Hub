# Module — `migrations/seed_data/demo01` (LLD)

The `migrations/seed_data/demo01` module is a **leaf module** with zero fan-in and zero fan-out, existing in complete isolation from the rest of the dependency graph. Its responsibility is to supply static JSON seed data—specifically `agents.json` and `tenant_configs.json`—that migration or bootstrap tooling consumes to populate a demo environment with initial agent specifications (orchestrator, architect, and specialized agents with URLs, capabilities, runtime configs, and auth settings) and tenant-specific configurations (LLM cache, MCP server endpoints, fallback agent behavior, agentic mode, and allowed AI models). The module has no programmatic collaborators; it is purely an input artifact.

Because this module declares no code exports and has no dependents, its **public surface** consists solely of the two JSON files themselves. Any consumer must read these files directly from disk or via a file-loading utility; there is no programmatic interface to import. This design pattern—treating static data as a module—keeps environment-specific seed data versioned and co-located with migration scripts, but it also means that changes to the schema or structure of these files require coordination with whatever tooling parses them.

For a complete file listing and individual file purposes within `migrations/seed_data/demo01`, see the **Codebase Guide** entry for this module.

_Domain hint: `Database migrations / environment bootstrap seed data for a multi-tenant AI agent platform`_

## Responsibility

Provides static JSON seed data for the demo01 environment, defining initial agent specifications (orchestrator, architect, and other specialized agents with URLs, capabilities, runtime configs, and auth settings) and tenant-specific configurations (LLM cache, MCP server endpoints, fallback agent behavior, agentic mode, and allowed AI models). This module is isolated in the dependency graph, serving as input data consumed by migration or bootstrap tooling to populate a demo environment.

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
| `migrations/seed_data/demo01/agents.json` | Provides seed data configuration for demo01 environment defining agent specifications including o… | `Agent configuration data for demo01 environment` |
| `migrations/seed_data/demo01/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment. Contains tenant-specifi… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__demo01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

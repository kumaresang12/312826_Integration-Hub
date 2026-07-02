# Module — `migrations/seed_data/uat01` (LLD)

The `migrations/seed_data/uat01` module delivers environment-specific JSON fixtures consumed by database migration scripts to populate the UAT01 deployment with tenant configurations and agent registrations. Its public surface comprises `agents.json` and `tenant_configs.json`, which encode agent metadata (capabilities, runtime settings, status) and tenant-level settings (LiteLLM proxy endpoints, caching policies, MCP integration flags, orchestration toggles, allowed models). Both files function as declarative input data rather than executable logic, making this a leaf module with zero fan-in and zero fan-out—no other module imports from it, and it depends on nothing within the codebase.

This isolation is intentional: seed data modules act as configuration boundaries that migration runners consume via file I/O rather than language-level imports. The absence of collaborators simplifies auditability for environment-specific state, but readers should note that changes here directly affect the UAT01 database schema population, requiring coordination with the migration scripts that parse these fixtures. The module's small file count (five entries, some duplicated in the sample listing) suggests a tightly scoped footprint, though the duplication hint may indicate repeated references to the same `tenant_configs.json` entry.

For a complete file listing and line-level detail, consult the Codebase Guide entry for `migrations/seed_data/uat01`.

_Domain hint: `Database migration / environment seed data for a multi-tenant AI agent platform`_

## Responsibility

Provides environment-specific seed data (JSON fixtures) for the UAT01 deployment, used by database migrations to bootstrap tenant configurations and agent registrations. Contains `agents.json` defining agent metadata, capabilities, runtime settings, and status, alongside `tenant_configs.json` specifying tenant-level LiteLLM proxy settings, caching, MCP integration, agent orchestration flags, and allowed models. This module is isolated (no code dependencies) and serves as static input data consumed by migration scripts.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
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
| `migrations/seed_data/uat01/agents.json` | Provides seed data for UAT01 environment agents, defining agent configurations including metadata… | `agent_id`, `agent_name`, `display_name`, … (+19) |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides tenant configuration data for the demo02 environment, specifying LiteLLM proxy settings,… | `tenant_id`, `tenant_name`, `litellm_proxy_url`, … (+12) |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides tenant configuration data for the demo02 environment, specifying LiteLLM proxy settings,… | `tenant_id`, `tenant_name`, `litellm_proxy_url`, … (+12) |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides tenant configuration data for the demo02 environment, specifying LiteLLM proxy settings,… | `tenant_id`, `tenant_name`, `litellm_proxy_url`, … (+12) |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides tenant configuration data for the demo02 environment, specifying LiteLLM proxy settings,… | `tenant_id`, `tenant_name`, `litellm_proxy_url`, … (+12) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__uat01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

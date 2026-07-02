# Module — `migrations/seed_data/demo01` (LLD)

The `migrations/seed_data/demo01` module is a leaf directory with zero fan-in and zero fan-out, containing static JSON fixtures that define agent specifications and tenant configurations for the demo01 environment. Its public surface consists of `agents.json` and `tenant_configs.json`, which encode orchestrator agents, specialized worker agents (with URLs, capabilities, runtime configs, and auth settings), and tenant-level settings such as LLM caching policies, MCP server endpoints, fallback behaviors, and allowed AI models. Because no other module imports these files programmatically, the module acts as pure input data consumed during migration or seeding workflows outside the runtime dependency graph.

This isolation means changes to agent or tenant definitions here propagate only through the database bootstrap path, not through compile-time or runtime imports. The absence of collaborators suggests that any tooling or migration script reading these files does so via filesystem I/O rather than through language-level module boundaries, leaving the coupling between this data and the migration runner implicit. Reviewers should verify that schema changes in the application layer remain in sync with the structure of these JSON documents, as the type system offers no compile-time enforcement at this boundary.

For the complete file listing and line-level purpose annotations, consult the Codebase Guide entry for `migrations/seed_data/demo01`.

_Domain hint: `Database migrations / environment bootstrap seed data for a multi-tenant agent orchestration platform`_

## Responsibility

Provides static JSON seed data for the demo01 environment, containing agent specifications (orchestrator, architect, and other specialized agents with URLs, capabilities, runtime configs, and auth settings) and tenant configurations (LLM caching, MCP server URLs, fallback agent behavior, agentic mode, and allowed AI models). This module is isolated in the dependency graph and serves as input data for database migration/seeding processes.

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
| `migrations/seed_data/demo01/tenant_configs.json` | Provides seed data for tenant configurations in the demo01 environment. It defines settings for L… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__demo01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

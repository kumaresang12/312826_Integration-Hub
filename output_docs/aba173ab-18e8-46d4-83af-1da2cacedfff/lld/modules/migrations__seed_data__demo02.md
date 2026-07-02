# Module — `migrations/seed_data/demo02` (LLD)

The `migrations/seed_data/demo02` directory holds static JSON fixtures for bootstrapping agent records in a specific demo environment, standing completely isolated from the codebase with zero fan-in and zero fan-out. Its sole public surface is `agents.json`, a data file rather than a compiled artifact, consumed by a migration or seeding script at runtime rather than through import statements. This makes the module a pure data leaf: no code dependencies flow into or out of it, and it exists solely to supply known-good configuration records for agent identity, capabilities, runtime parameters, skills, I/O modes, and integration endpoints.

Because the module exposes no code symbols and depends on nothing, it offers the simplest possible contract: a migration runner reads `agents.json` and writes records to persistent storage. The zero-coupling design ensures that schema evolution or environment duplication—creating demo03, for instance—requires only copying the directory and updating the JSON payload. The trade-off is that correctness rests entirely on JSON schema validation performed elsewhere; a malformed capability key or missing lifecycle field will surface at runtime, not at build time.

For the single file inside this module and its role in the migration workflow, consult the **Codebase Guide** entry for `migrations/seed_data/demo02`.

_Domain hint: `Agent registry / AI agent orchestration platform seed data`_

## Responsibility

Provides static seed data (JSON) for initializing agent records in the demo02 demo/test environment. Each entry describes an agent's identity, capabilities, runtime configuration, skills, supported I/O modes, integration endpoints, and lifecycle metadata used to bootstrap or reset the system state. This module is isolated with no code-level dependencies and is presumably consumed by a migration or seeding script at runtime rather than through code imports.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 1 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `agents.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/demo02/agents.json` | Provides seed data for agents in the demo02 environment. Contains configuration records for multi… | `agent_id`, `agent_name`, `display_name`, … (+19) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__demo02.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

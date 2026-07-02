# Module — `migrations/seed_data/demo02`

_Domain hint: `Agent registry / AI agent orchestration platform seed data`_

## Responsibility

Provides static seed data (JSON) for initializing agent records in the demo02 demo/test environment. Each entry describes an agent's identity, capabilities, runtime configuration, skills, supported I/O modes, integration endpoints, and lifecycle metadata used to bootstrap or reset the system state. This module is isolated with no code-level dependencies and is presumably consumed by a migration or seeding script at runtime rather than through code imports.

## Public surface

- `agents.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/demo02/agents.json` | Provides seed data for agents in the demo02 environment. Contains configuration records for multi… | `agent_id`, `agent_name`, `display_name`, … (+19) |

---

See also: [Modules index](index.md) — every module in this run.

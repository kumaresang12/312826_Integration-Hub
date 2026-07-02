# Module — `migrations/seed_data/demo01`

_Domain hint: `Demo/seed data provisioning for a multi-agent system`_

## Responsibility

Holds static seed data for the 'demo01' demonstration environment, specifically an `agents.json` file that predefines a set of agent instances (orchestrator, architect, and specialized agents) along with their runtime configurations, skills, and authentication credentials. This module is consumed at system initialization / database seeding time to bootstrap a working demo deployment. It has no code dependencies and is isolated in the module graph.

## Public surface

- `agents.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/demo01/agents.json` | Provides seed data defining agent configurations for the demo01 environment, including agent capa… | `Agent configuration records` |

---

See also: [Modules index](index.md) — every module in this run.

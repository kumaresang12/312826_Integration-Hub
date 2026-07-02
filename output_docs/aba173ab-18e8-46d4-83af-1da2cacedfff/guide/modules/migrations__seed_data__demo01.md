# Module — `migrations/seed_data/demo01`

_Domain hint: `Database seeding / demo environment provisioning for a multi-agent system`_

## Responsibility

Provides static seed data for bootstrapping the demo01 demonstration environment, specifically defining two preconfigured agent records — an orchestrator agent (`orchestrator-001`) and an architect agent (`architect-002`) — along with their runtime settings, capabilities, and skills. This module is isolated in the dependency graph and functions as a data fixture consumed by the migration/seeding infrastructure at initialization time.

## Public surface

- `orchestrator-001`
- `architect-002`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/demo01/agents.json` | Provides seed data for initializing demo01 environment agents, defining two agent configurations:… | `orchestrator-001`, `architect-002` |

---

See also: [Modules index](index.md) — every module in this run.

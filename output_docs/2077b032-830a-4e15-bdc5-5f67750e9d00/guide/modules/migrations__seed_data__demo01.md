# Module — `migrations/seed_data/demo01`

_Domain hint: `Database migrations / tenant seed data for a multi-agent orchestration platform`_

## Responsibility

Provides static seed data for the 'demo01' tenant, specifically declaring initial agent records ('Polymorphic Agent' orchestrator and 'Blueprint Architect') with their capabilities, runtime settings, and API endpoint configurations. This module is isolated in the dependency graph, serving purely as bootstrap/fixture data consumed by an external migration or seeding process.

## Public surface

- `agents.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/demo01/agents.json` | Provides seed data configuration for agents in the demo01 tenant, defining two agents: a 'Polymor… | — |

---

See also: [Modules index](index.md) — every module in this run.

# Module — `migrations/seed_data/devops11`

_Domain hint: `DevOps agent registry / seed data for a multi-tenant agent orchestration platform`_

## Responsibility

Provides seed data for the devops11 environment, specifically a JSON fixture describing agent configurations (identity, provider, protocol, skills, runtime, and lifecycle status) used to bootstrap agent records for a tenant. This module is isolated in the dependency graph and functions purely as a static data source consumed by migration/seeding tooling.

## Public surface

- `agents.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/devops11/agents.json` | Provides seed data for agents in the devops11 environment. Contains agent configurations includin… | `agent_id`, `agent_name`, `display_name`, … (+19) |

---

See also: [Modules index](index.md) — every module in this run.

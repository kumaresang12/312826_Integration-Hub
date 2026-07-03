# Module — `migrations/seed_data/demo01`

_Domain hint: `Database seeding / demo environment bootstrap for a multi-agent system`_

## Responsibility

Contains seed data for the `demo01` demo environment, specifically an `agents.json` file that defines the initial set of agents (orchestrator, architect, and other specialized agents) with their URLs, capabilities, runtime configs, and authentication settings. This module is isolated in the dependency graph — it is a static data asset consumed at migration/seed time rather than imported by other code modules.

## Public surface

- `agents.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/demo01/agents.json` | Provides seed data configuration for demo01 environment defining agent specifications including o… | `Agent configuration data for demo01 environment` |

---

See also: [Modules index](index.md) — every module in this run.

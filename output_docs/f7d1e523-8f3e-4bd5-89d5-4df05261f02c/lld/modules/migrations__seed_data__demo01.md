# Module — `migrations/seed_data/demo01` (LLD)

The `migrations/seed_data/demo01` module is a zero-fan-in, zero-fan-out leaf that exists purely as a static data asset; it defines the initial agent topology for the `demo01` demo environment through a single `agents.json` file. That file specifies orchestrator, architect, and specialized agents along with their URLs, capabilities, runtime configurations, and authentication settings, consumed at migration or seed time rather than imported as a compile-time dependency. The absence of any collaborators confirms this module sits outside the runtime dependency graph—no code reaches into it at runtime, and it reaches into no other module.

The public surface exposes only `agents.json`, which is read by migration scripts or infrastructure tooling that bootstraps the demo environment. Because this is a data-only module with no executable surface, the fan-in and fan-out both remain zero; the file is pulled by external orchestration rather than referenced via import statements. This isolation makes `demo01` easy to version, replace, or extend without risking side effects on application modules.

For the file-level detail and the exact structure of `agents.json`, consult the **Codebase Guide** entry for `migrations/seed_data/demo01`, which enumerates the single file and its seeding purpose.

_Domain hint: `Database seeding / demo environment bootstrap for a multi-agent system`_

## Responsibility

Contains seed data for the `demo01` demo environment, specifically an `agents.json` file that defines the initial set of agents (orchestrator, architect, and other specialized agents) with their URLs, capabilities, runtime configs, and authentication settings. This module is isolated in the dependency graph — it is a static data asset consumed at migration/seed time rather than imported by other code modules.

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
| `migrations/seed_data/demo01/agents.json` | Provides seed data configuration for demo01 environment defining agent specifications including o… | `Agent configuration data for demo01 environment` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__demo01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

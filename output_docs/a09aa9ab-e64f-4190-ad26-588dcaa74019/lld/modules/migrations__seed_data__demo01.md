# Module — `migrations/seed_data/demo01` (LLD)

The `migrations/seed_data/demo01` module sits at the edge of the dependency graph with **zero fan-in and zero fan-out**, functioning as a pure data leaf. Its single responsibility is to supply static JSON configuration for a demonstration environment — specifically `agents.json`, which enumerates orchestrator, architect, and specialized agent instances along with their runtime parameters, skill mappings, and authentication tokens. Because no other module imports from this path, the seed data is consumed only at system initialization or database bootstrap time, outside the regular module dependency chain.

The **public surface** consists solely of `agents.json`, a declarative artifact rather than executable code. This isolation is by design: seed data modules like `demo01` avoid coupling to the application layer, ensuring that test or demo fixtures remain stable even as the domain logic evolves. The absence of collaborators and the non-degraded status confirm that this module holds well-formed, read-only configuration without implementation drift.

For a complete file inventory and any accompanying documentation (migration scripts, README notes on agent credential rotation), consult the **Codebase Guide** entry for `migrations/seed_data/demo01`.

_Domain hint: `Demo/seed data provisioning for a multi-agent system`_

## Responsibility

Holds static seed data for the 'demo01' demonstration environment, specifically an `agents.json` file that predefines a set of agent instances (orchestrator, architect, and specialized agents) along with their runtime configurations, skills, and authentication credentials. This module is consumed at system initialization / database seeding time to bootstrap a working demo deployment. It has no code dependencies and is isolated in the module graph.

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
| `migrations/seed_data/demo01/agents.json` | Provides seed data configuration for demo01 environment, defining multiple agent instances (orche… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__demo01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

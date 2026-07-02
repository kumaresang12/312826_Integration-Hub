# Module — `migrations/seed_data/demo01` (LLD)

The `migrations/seed_data/demo01` directory exists solely to provision a static demonstration environment with no runtime dependencies or dependents—a pure leaf module with zero fan-in and zero fan-out. Its single public surface element, `agents.json`, defines a preset roster of agent instances (orchestrator, architect, specialized workers) along with their runtime configurations, skill manifests, and authentication credentials, consumed only during database seeding or system initialization. This isolation means the module carries no coupling risk: changes to the seed data cannot propagate compile-time or runtime failures into the rest of the codebase.

Because no other module depends on `migrations/seed_data/demo01`, it serves as a safely mutable fixture for onboarding or integration testing without triggering cascading updates. The substrate confirms one file and no degraded elements, so the seed data remains trivial to inspect or replace. For teams needing to fork a new demonstration environment, cloning this directory and adjusting `agents.json` offers the cleanest path forward without touching migration logic or production data loaders.

The Codebase Guide entry for `migrations/seed_data/demo01` enumerates the single file inside and documents the JSON schema that downstream seed runners expect.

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
| `migrations/seed_data/demo01/agents.json` | Provides seed data defining agent configurations for the demo01 environment, including agent capa… | `Agent configuration records` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__demo01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

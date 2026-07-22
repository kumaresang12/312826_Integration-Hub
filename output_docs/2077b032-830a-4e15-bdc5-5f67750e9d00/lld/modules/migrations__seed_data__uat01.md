# Module — `migrations/seed_data/uat01` (LLD)

The `migrations/seed_data/uat01` module holds environment-specific JSON fixtures for the UAT01 deployment, defining a catalog of AI agents—Polymorphic Agent, Blueprint Architect, Value Analyst—with metadata, capabilities, runtime settings, and skill associations. With zero fan-in and zero fan-out, this is a pure leaf module in the dependency graph; the single file `agents.json` is consumed by external migration or seeding tooling rather than imported by application code. The public surface exposes only the fixture itself, making this module's role narrow and explicit: stable seed data for one environment's agent registry.

Because the module sits outside the runtime import graph, changes here ripple only into deployment pipelines and test harnesses, never into compiled artefacts or server startup paths. The isolation simplifies reasoning about versioning and rollback: `uat01` fixtures can diverge from production without touching business logic. For the full file manifest and any additional seeding artefacts, see the **Codebase Guide** entry for `migrations/seed_data/uat01`.

_Domain hint: `AI agent configuration / database seeding for UAT environment`_

## Responsibility

Holds environment-specific seed data for the `uat01` deployment, providing a JSON fixture that defines a catalog of AI agents (e.g., Polymorphic Agent, Blueprint Architect, Value Analyst) along with their metadata, capabilities, runtime settings, and associated skills. This module is isolated in the dependency graph and is consumed externally by migration/seeding tooling rather than imported by other code modules.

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
| `migrations/seed_data/uat01/agents.json` | Provides seed data for the uat01 environment containing configuration for multiple AI agents (Pol… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__uat01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

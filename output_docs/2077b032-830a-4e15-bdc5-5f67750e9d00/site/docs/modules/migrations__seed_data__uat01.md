# Module — `migrations/seed_data/uat01`

_Domain hint: `AI agent configuration / database seeding for UAT environment`_

## Responsibility

Holds environment-specific seed data for the `uat01` deployment, providing a JSON fixture that defines a catalog of AI agents (e.g., Polymorphic Agent, Blueprint Architect, Value Analyst) along with their metadata, capabilities, runtime settings, and associated skills. This module is isolated in the dependency graph and is consumed externally by migration/seeding tooling rather than imported by other code modules.

## Public surface

- `agents.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/uat01/agents.json` | Provides seed data for the uat01 environment containing configuration for multiple AI agents (Pol… | — |

---

See also: [Modules index](index.md) — every module in this run.

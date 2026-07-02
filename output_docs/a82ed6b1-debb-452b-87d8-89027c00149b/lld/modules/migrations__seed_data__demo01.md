# Module — `migrations/seed_data/demo01` (LLD)

The `migrations/seed_data/demo01` module supplies static fixture data for bootstrapping the demonstration environment, defining two preconfigured agent records—`orchestrator-001` and `architect-002`—that the migration infrastructure consumes at system initialization. With zero fan-in and zero fan-out, this module sits entirely outside the runtime dependency graph; it is a pure data artifact read once during seeding rather than imported by application code. The public surface exposes only the two agent identifiers, reflecting the narrow scope of a single-purpose fixture module.

This isolation is typical for seed data modules, which exist to provision a known-good state rather than participate in runtime composition. No collaborators depend on this module and it depends on no others, making it a true leaf in the codebase topology. The single `agents.json` file holds the agent definitions, including runtime settings, capabilities, and skills, ensuring that the demo01 environment spins up consistently across deployments.

For the complete file listing and additional context about this module's role in the migration pipeline, consult the **Codebase Guide** entry for `migrations/seed_data/demo01`.

_Domain hint: `Database seeding / demo environment provisioning for a multi-agent system`_

## Responsibility

Provides static seed data for bootstrapping the demo01 demonstration environment, specifically defining two preconfigured agent records — an orchestrator agent (`orchestrator-001`) and an architect agent (`architect-002`) — along with their runtime settings, capabilities, and skills. This module is isolated in the dependency graph and functions as a data fixture consumed by the migration/seeding infrastructure at initialization time.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 2 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `orchestrator-001`
- `architect-002`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/demo01/agents.json` | Provides seed data for initializing demo01 environment agents, defining two agent configurations:… | `orchestrator-001`, `architect-002` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__demo01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

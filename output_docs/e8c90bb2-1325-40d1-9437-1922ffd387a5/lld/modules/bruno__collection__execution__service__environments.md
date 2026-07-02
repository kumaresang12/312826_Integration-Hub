# Module — `bruno-collection/Execution Service/environments` (LLD)

The `bruno-collection/Execution Service/environments` module is a leaf configuration node with zero fan-in and zero fan-out, containing a single Bruno environment file that defines six variables—`BASE_URL`, `tenant_id`, `workflow_id`, `step_id`, `token`, and `journey_id`—for local API testing against the Execution Service. Its public surface consists entirely of these environment placeholders, which other Bruno request collections interpolate at runtime but do not import programmatically, explaining the absence of collaborators in the dependency graph. This isolation is typical for environment-specific configuration: the module exists to be *selected* by the Bruno runtime rather than *required* by other modules.

The lack of dependent modules signals that this is strictly a tooling artifact rather than a reusable library; no production code or sibling modules consume `local.bru` directly. If the Execution Service grows additional environment profiles (staging, CI, production-mirror), they would appear as peers here, each exporting an identical symbol set with distinct values. The single-file structure keeps the module's scope minimal—there is no layering to violate and no side-effect surface beyond the variable declarations themselves.

For the complete file manifest and metadata about `local.bru`, see the Codebase Guide entry for `bruno-collection/Execution Service/environments`.

_Domain hint: `API testing / workflow execution service configuration`_

## Responsibility

Provides Bruno environment configuration for local development of the Execution Service, defining variables like `BASE_URL`, `tenant_id`, `workflow_id`, `step_id`, `token`, and `journey_id` that are referenced by Bruno API request collections when targeting a local environment. This module is isolated with no inter-module dependencies in the graph.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 6 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `BASE_URL`
- `tenant_id`
- `workflow_id`
- `step_id`
- `token`
- `journey_id`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/Execution Service/environments/local.bru` | Configuration file defining environment variables for local development of the Execution Service,… | `BASE_URL`, `tenant_id`, `workflow_id`, … (+3) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/bruno__collection__execution__service__environments.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

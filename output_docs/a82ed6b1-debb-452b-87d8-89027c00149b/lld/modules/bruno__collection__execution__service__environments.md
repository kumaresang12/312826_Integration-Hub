# Module — `bruno-collection/Execution Service/environments` (LLD)

The `bruno-collection/Execution Service/environments` module surfaces six configuration variables—`BASE_URL`, `tenant_id`, `workflow_id`, `step_id`, `journey_id`, and `token`—that parameterize Bruno HTTP requests targeting the Execution Service during local development. With zero fan-in and zero fan-out, this is a pure leaf module: no other module consumes its exported symbols, and it imports nothing from the rest of the codebase. Its isolation reflects the runtime boundary between the API test harness and the service under test; the variables exist solely to populate request templates in the Bruno collection, not to thread through application logic.

Because the substrate shows no collaborators and a single file (`local.bru`), the module's coupling surface is minimal. The public exports are declarative identifiers rather than executable code, which means changes here propagate only when an engineer manually updates a Bruno request. This design keeps environment configuration orthogonal to the Execution Service implementation, avoiding the layering violation of embedding test fixtures inside production modules.

For file-level detail—including how `local.bru` structures the variable definitions—consult the Codebase Guide entry for this module, which enumerates the single file and its purpose within the Bruno collection hierarchy.

_Domain hint: `Workflow/journey execution service — API testing environment configuration`_

## Responsibility

Provides Bruno API client environment configuration for local development of the Execution Service, defining the base URL and identifier variables (tenant, workflow, step, journey, auth token) used when invoking Execution Service endpoints from Bruno request collections. This module is isolated with no inter-module dependencies.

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
| `bruno-collection/Execution Service/environments/local.bru` | Defines environment configuration for local development of the Execution Service, providing base… | `BASE_URL`, `tenant_id`, `workflow_id`, … (+3) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/bruno__collection__execution__service__environments.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

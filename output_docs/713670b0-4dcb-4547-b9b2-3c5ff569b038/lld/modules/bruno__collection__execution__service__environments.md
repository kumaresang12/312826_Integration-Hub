# Module — `bruno-collection/Execution Service/environments` (LLD)

The `bruno-collection/Execution Service/environments` module serves as a pure configuration leaf, exporting six environment variables (`BASE_URL`, `tenant_id`, `workflow_id`, `step_id`, `journey_id`, `token`) that parameterize HTTP requests within the Bruno API testing collection. With zero fan-in and zero fan-out, this module stands isolated in the dependency graph—it consumes no other modules and no other modules consume it—meaning its sole purpose is to supply runtime values to the Bruno client itself rather than participate in any software composition. The public surface enumerates the identifiers required to interact with the Execution Service API during local development, anchoring request definitions to a stable set of test data.

Because this module has no collaborators and carries no code logic, it functions exclusively as a data fixture for the HTTP client tooling. The single file `local.bru` materializes the environment schema, and any changes to endpoint URLs or test identifiers will manifest here. Developers onboarding to the Execution Service test suite should treat this module as the source of truth for environment-specific configuration, noting that the exported symbols act as template variables rather than programmatic dependencies.

For the complete file listing and additional metadata, consult the Codebase Guide entry for `bruno-collection/Execution Service/environments`.

_Domain hint: `Workflow execution service — API testing environment`_

## Responsibility

Provides Bruno environment configuration for local development against the Execution Service API, supplying the `BASE_URL` endpoint and shared identifiers (`tenant_id`, `workflow_id`, `step_id`, `journey_id`, `token`) used by request definitions in the collection. This module is isolated in the dependency graph and functions purely as configuration data for the Bruno HTTP client.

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
| `bruno-collection/Execution Service/environments/local.bru` | Defines environment configuration for local development of the Execution Service API, including b… | `BASE_URL`, `tenant_id`, `workflow_id`, … (+3) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/bruno__collection__execution__service__environments.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

# Module — `deploy` (LLD)

The `deploy` module sits at zero fan-in and zero fan-out within the repository's dependency graph, serving deployment tooling rather than application code. Its single responsibility is to provide environment variable mappings for the integration-hub service: production values are sourced from AWS SSM Parameter Store while local development consumes the exported `localDefaults` object. This isolation is intentional—deployment configuration holds no business logic and should never be imported by runtime modules.

The public surface exposes only `localDefaults`, which deployment scripts and local environment bootstrappers reference when SSM parameters are unavailable. No other modules in the codebase depend on `deploy`, and it depends on none in return; the sole external collaborator is AWS SSM Parameter Store, queried at deploy-time to populate production secrets. This makes `deploy` a true leaf module in the runtime sense, though its artifacts flow outward through CI/CD pipelines rather than inward through module imports.

The Codebase Guide entry for `deploy` catalogs the single file inside: `values.yaml`, which declares the environment variable schema and SSM parameter paths. Reviewers should verify that secrets never leak into `localDefaults` and that production mappings remain synchronized with the Parameter Store namespace conventions.

_Domain hint: `Deployment / infrastructure configuration for the integration-hub service`_

## Responsibility

Provides deployment configuration for the integration-hub service by declaring environment variable mappings backed by AWS SSM Parameter Store for production and supplying `localDefaults` for local development. This module is isolated in the dependency graph (no intra-repo fan-in or fan-out) and is consumed by deployment tooling rather than application code.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 1 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `localDefaults`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `deploy/values.yaml` | Defines deployment configuration values for the integration-hub service, mapping environment vari… | `Environment variable configurations`, `localDefaults` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/deploy.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

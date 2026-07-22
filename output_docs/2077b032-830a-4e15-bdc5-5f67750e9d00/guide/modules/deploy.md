# Module — `deploy`

_Domain hint: `Deployment / infrastructure configuration for the integration-hub service`_

## Responsibility

Provides deployment configuration for the integration-hub service by declaring environment variable mappings backed by AWS SSM Parameter Store for production and supplying `localDefaults` for local development. This module is isolated in the dependency graph (no intra-repo fan-in or fan-out) and is consumed by deployment tooling rather than application code.

## Public surface

- `localDefaults`

## Collaborators

- `AWS SSM Parameter Store`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `deploy/values.yaml` | Defines deployment configuration values for the integration-hub service, mapping environment vari… | `Environment variable configurations`, `localDefaults` |

---

See also: [Modules index](index.md) — every module in this run.

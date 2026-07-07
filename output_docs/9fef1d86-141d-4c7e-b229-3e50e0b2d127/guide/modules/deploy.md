# Module — `deploy`

_Domain hint: `Deployment / Infrastructure configuration for integration-hub`_

## Responsibility

Provides the Kubernetes deployment configuration (`values.yaml`) for the integration-hub application, mapping environment variables from environment configs, AWS SSM Parameter Store, and local defaults for development. This module is isolated in the dependency graph and serves as deployment/infrastructure configuration rather than application code.

## Public surface

- `values.yaml`
- `localDefaults`

## Collaborators

- `environment configs`
- `AWS SSM Parameter Store`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `deploy/values.yaml` | This file defines the Kubernetes deployment configuration values for the integration-hub applicat… | `Environment variables for integration-hub deployment`, `localDefaults configuration for local development` |

---

See also: [Modules index](index.md) — every module in this run.

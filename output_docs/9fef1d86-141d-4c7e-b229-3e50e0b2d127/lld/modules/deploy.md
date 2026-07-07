# Module — `deploy` (LLD)

The `deploy` module sits at the boundary between application code and runtime infrastructure, holding a single `values.yaml` that declares Kubernetes deployment configuration for integration-hub. With zero fan-in and zero fan-out, it occupies an isolated position in the dependency graph—no other modules import from it, and it imports no application logic. This isolation is intentional: deployment manifests reference environment configs and AWS SSM Parameter Store paths but don't participate in compile-time or runtime coupling with the codebase's functional modules.

The public surface comprises `values.yaml` itself and `localDefaults`, both serving as contract points for CI/CD pipelines and local development workflows rather than for other modules. Because this module carries no programmatic collaborators within the repository, it functions purely as declarative infrastructure—a leaf in the conceptual dependency tree, though technically outside the application's module graph. Teams provisioning new environments or debugging container startup will look here for environment variable mappings and resource limits; teams refactoring business logic can safely ignore it.

For the file-level breakdown—including the detailed `values.yaml` structure—refer to the **deploy** entry in the Codebase Guide.

_Domain hint: `Deployment / Infrastructure configuration for integration-hub`_

## Responsibility

Provides the Kubernetes deployment configuration (`values.yaml`) for the integration-hub application, mapping environment variables from environment configs, AWS SSM Parameter Store, and local defaults for development. This module is isolated in the dependency graph and serves as deployment/infrastructure configuration rather than application code.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 2 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `values.yaml`
- `localDefaults`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `deploy/values.yaml` | This file defines the Kubernetes deployment configuration values for the integration-hub applicat… | `Environment variables for integration-hub deployment`, `localDefaults configuration for local development` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/deploy.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

# Module — `k8s`

_Domain hint: `Kubernetes deployment / DevOps configuration for the integration-hub service`_

## Responsibility

Provides the top-level Kustomize configuration for deploying the integration-hub application to Kubernetes. It aggregates resources from a `base` overlay and pins the container image (`reinvention-ai/integration-hub:latest`) used by the deployment. This module is isolated in the code dependency graph — it is consumed by Kubernetes tooling (kubectl/kustomize) rather than by other code modules.

## Public surface

- `Kustomization`

## Collaborators

- `base`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/kustomization.yaml` | This file serves as the top-level Kustomize configuration for deploying the integration-hub appli… | `Kustomization` |

---

See also: [Modules index](index.md) — every module in this run.

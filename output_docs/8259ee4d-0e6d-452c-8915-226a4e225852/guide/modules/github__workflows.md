# Module — `.github/workflows`

_Domain hint: `CI/CD infrastructure for Integration Hub deployment`_

## Responsibility

Defines GitHub Actions CI/CD workflow configuration for the Integration Hub application. The active workflow (`build-integration-hub.yml`) delegates to a reusable external Python build/publish workflow (`Accenture-NEU/312826_ci-cd/.github/workflows/py-build-publish.yml@dev`) to build Docker images, package Kubernetes manifests, and publish artifacts to AWS ECR and S3. An archived legacy workflow (`integrationhub.yml.old`) previously handled combined build-and-deploy to EKS but has been superseded. This module is isolated with no in-repo code dependencies.

## Public surface

- `build-integration-hub workflow`

## Collaborators

- `Accenture-NEU/312826_ci-cd/.github/workflows/py-build-publish.yml@dev`
- `Accenture-NEU/312826_ci-cd/.github/workflows/py-k8s-build-deploy.yml@dev`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `.github/workflows/build-integration-hub.yml` | GitHub Actions workflow configuration that orchestrates the build and publish process for the Int… | `build-integration-hub workflow` |
| `.github/workflows/integrationhub.yml.old` | Legacy GitHub Actions workflow configuration for building, testing, and deploying the Integration… | `reinvention-ai/integration-hub`, `k8s-namespace: integration-hub` |

---

See also: [Modules index](index.md) — every module in this run.

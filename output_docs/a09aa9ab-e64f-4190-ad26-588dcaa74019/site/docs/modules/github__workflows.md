# Module — `.github/workflows`

_Domain hint: `CI/CD pipeline configuration for a Python-based Integration Hub deployed to Kubernetes`_

## Responsibility

Defines the GitHub Actions CI/CD entrypoint for the Integration Hub application. Triggers on pull requests and pushes to designated branches and delegates the actual build, test, and deployment (to AWS ECR/EKS) work to a reusable external workflow `py-k8s-build-deploy.yml`. This module is isolated within the repo's code dependency graph, serving purely as pipeline configuration.

## Public surface

- `integrationhub.yml`

## Collaborators

- `Accenture-NEU/312826_ci-cd/.github/workflows/py-k8s-build-deploy.yml@dev`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `.github/workflows/integrationhub.yml` | Defines a GitHub Actions workflow that orchestrates the CI/CD pipeline for the Integration Hub ap… | — |

---

See also: [Modules index](index.md) — every module in this run.

# Module — `.github/workflows`

_Domain hint: `DevOps / CI-CD pipeline automation`_

## Responsibility

Defines the GitHub Actions CI/CD pipeline for the Integration Hub application, orchestrating Docker image builds, tests, AWS ECR image pushes, and EKS deployments by delegating to a reusable `py-k8s-build-deploy.yml` workflow hosted in the `Accenture-NEU/312826_ci-cd` repository. This module is isolated within the code dependency graph (it is configuration, not code) and serves as the operational entry point that ties the repository's build/deploy lifecycle to shared organizational CI infrastructure and AWS cloud targets.

## Public surface

- `integrationhub.yml`

## Collaborators

- `Accenture-NEU/312826_ci-cd/.github/workflows/py-k8s-build-deploy.yml`
- `AWS ECR`
- `AWS EKS`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `.github/workflows/integrationhub.yml` | GitHub Actions workflow configuration file that orchestrates CI/CD pipeline for the Integration H… | — |

---

See also: [Modules index](index.md) — every module in this run.

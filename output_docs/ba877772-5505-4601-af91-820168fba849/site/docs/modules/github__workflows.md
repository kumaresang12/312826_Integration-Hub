# Module — `.github/workflows`

_Domain hint: `CI/CD automation and DevOps for a Python-based Integration Hub deployed to Kubernetes/EKS`_

## Responsibility

Defines the GitHub Actions CI/CD workflow for the Integration Hub application. This module orchestrates the build, test, and deployment pipeline to Amazon ECR and EKS by delegating execution to a reusable workflow (`py-k8s-build-deploy.yml`) hosted in the centralized `Accenture-NEU/312826_ci-cd` repository. It is an isolated infrastructure/automation module with no in-repo dependencies.

## Public surface

- `integrationhub.yml`

## Collaborators

- `Accenture-NEU/312826_ci-cd/.github/workflows/py-k8s-build-deploy.yml@dev`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `.github/workflows/integrationhub.yml` | Defines a GitHub Actions workflow that automates the CI/CD pipeline for the Integration Hub appli… | — |

---

See also: [Modules index](index.md) — every module in this run.

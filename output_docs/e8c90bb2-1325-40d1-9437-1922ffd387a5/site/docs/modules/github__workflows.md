# Module — `.github/workflows`

_Domain hint: `DevOps / CI-CD automation for the Integration Hub service`_

## Responsibility

Defines the GitHub Actions CI/CD entry-point workflow for the Integration Hub application. It triggers on repository events and delegates the actual build, test, container image publish to AWS ECR, and deployment to AWS EKS steps to a shared reusable workflow (`py-k8s-build-deploy.yml`) hosted in `Accenture-NEU/312826_ci-cd`, parameterized per environment.

## Public surface

- `integrationhub.yml`

## Collaborators

- `Accenture-NEU/312826_ci-cd/.github/workflows/py-k8s-build-deploy.yml`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `.github/workflows/integrationhub.yml` | This GitHub Actions workflow file orchestrates the CI/CD pipeline for the Integration Hub applica… | — |

---

See also: [Modules index](index.md) — every module in this run.

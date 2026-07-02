# Module — `.github/workflows`

_Domain hint: `CI/CD automation and deployment orchestration for the Integration Hub`_

## Responsibility

Defines the GitHub Actions CI/CD workflow for the Integration Hub application by delegating to a reusable workflow (`py-k8s-build-deploy.yml`) hosted in the `Accenture-NEU/312826_ci-cd` repository, which handles building, testing, and deploying the app to AWS ECR and EKS. This module is isolated in the code dependency graph as it consists solely of workflow configuration rather than importable code.

## Public surface

- `integrationhub.yml`

## Collaborators

- `Accenture-NEU/312826_ci-cd/.github/workflows/py-k8s-build-deploy.yml`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `.github/workflows/integrationhub.yml` | Defines a GitHub Actions workflow for the Integration Hub application that orchestrates continuou… | — |

---

See also: [Modules index](index.md) — every module in this run.

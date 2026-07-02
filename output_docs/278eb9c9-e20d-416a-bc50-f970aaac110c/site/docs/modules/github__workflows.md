# Module — `.github/workflows`

_Domain hint: `DevOps / CI-CD automation for Integration Hub`_

## Responsibility

Defines the GitHub Actions CI/CD pipeline for the Integration Hub project. This workflow builds a Docker image, publishes it to AWS ECR, and deploys the application to an AWS EKS Kubernetes cluster by delegating to a shared reusable workflow (`py-k8s-build-deploy.yml`) hosted in the `Accenture-NEU/312826_ci-cd` repository. The module is isolated within this codebase (no internal fan-in/fan-out) and serves purely as external build/deploy automation configuration.

## Public surface

- `integrationhub.yml`

## Collaborators

- `Accenture-NEU/312826_ci-cd/.github/workflows/py-k8s-build-deploy.yml@dev`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `.github/workflows/integrationhub.yml` | This is a GitHub Actions workflow configuration file that orchestrates the CI/CD pipeline for Int… | `Docker image pushed to ECR`, `Kubernetes deployment to EKS` |

---

See also: [Modules index](index.md) — every module in this run.

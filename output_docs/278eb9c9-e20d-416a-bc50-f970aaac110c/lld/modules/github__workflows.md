# Module — `.github/workflows` (LLD)

The `.github/workflows` module contains a single pipeline definition, `integrationhub.yml`, that orchestrates continuous integration and deployment for the Integration Hub application. This workflow is a thin shim: it triggers on pushes to `main` or `dev` and immediately delegates image build, ECR publication, and EKS deployment to the reusable `py-k8s-build-deploy.yml` workflow hosted in the `Accenture-NEU/312826_ci-cd` repository. The delegation approach centralizes pipeline logic across multiple projects while this module supplies only the repository-specific parameters.

The module exhibits zero fan-in and zero fan-out within the codebase, which is expected for a GitHub Actions configuration directory—it sits entirely outside the runtime dependency graph. The single collaborator is external, meaning no internal Python modules import or reference this workflow; changes here affect only the CI/CD execution environment, not the application's behavior. This isolation simplifies reasoning about deployment changes but also means the workflow's health is invisible to static analysis of the Python codebase itself.

For the complete file inventory and additional context, consult the Codebase Guide entry for `.github/workflows`, which enumerates all workflow definitions and provides line-level detail on the build-deploy delegation pattern.

_Domain hint: `DevOps / CI-CD automation for Integration Hub`_

## Responsibility

Defines the GitHub Actions CI/CD pipeline for the Integration Hub project. This workflow builds a Docker image, publishes it to AWS ECR, and deploys the application to an AWS EKS Kubernetes cluster by delegating to a shared reusable workflow (`py-k8s-build-deploy.yml`) hosted in the `Accenture-NEU/312826_ci-cd` repository. The module is isolated within this codebase (no internal fan-in/fan-out) and serves purely as external build/deploy automation configuration.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 1 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `integrationhub.yml`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `.github/workflows/integrationhub.yml` | This is a GitHub Actions workflow configuration file that orchestrates the CI/CD pipeline for Int… | `Docker image pushed to ECR`, `Kubernetes deployment to EKS` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/github__workflows.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

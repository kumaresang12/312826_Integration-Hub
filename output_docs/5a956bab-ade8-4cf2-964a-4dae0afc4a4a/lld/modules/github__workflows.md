# Module — `.github/workflows` (LLD)

The `.github/workflows` directory serves as the system's composition root for continuous delivery, containing a single workflow file (`integrationhub.yml`) that delegates the entire build-test-deploy pipeline to a centralized reusable workflow in `Accenture-NEU/312826_ci-cd`. With zero fan-in and zero fan-out within this repository, the module exhibits full isolation from the application codebase—no Python modules import it, and it imports none of them—making it a pure infrastructure artifact. This isolation is typical of CI/CD automation but does mean that changes to build steps, test harnesses, or deployment targets require coordination with the external workflow definition rather than local iteration.

The public surface exposes only `integrationhub.yml`, which parameterizes the reusable workflow with repository-specific secrets and environment variables for Amazon ECR and EKS deployment. Because the module has no in-repo collaborators, developers modifying deployment configuration will find all logic either in this single file or in the referenced `py-k8s-build-deploy.yml` workflow hosted externally. The dependency on a centralized workflow reduces duplication across projects but introduces a cross-repository coupling that can complicate troubleshooting when pipeline failures occur.

For a complete file listing and line-level details, consult the Codebase Guide entry for `.github/workflows`, which enumerates the workflow YAML and any supporting documentation within this directory.

_Domain hint: `CI/CD automation and DevOps for a Python-based Integration Hub deployed to Kubernetes/EKS`_

## Responsibility

Defines the GitHub Actions CI/CD workflow for the Integration Hub application. This module orchestrates the build, test, and deployment pipeline to Amazon ECR and EKS by delegating execution to a reusable workflow (`py-k8s-build-deploy.yml`) hosted in the centralized `Accenture-NEU/312826_ci-cd` repository. It is an isolated infrastructure/automation module with no in-repo dependencies.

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
| `.github/workflows/integrationhub.yml` | Defines a GitHub Actions workflow that automates the CI/CD pipeline for the Integration Hub appli… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/github__workflows.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

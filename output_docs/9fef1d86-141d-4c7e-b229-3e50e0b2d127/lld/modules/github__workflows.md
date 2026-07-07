# Module — `.github/workflows` (LLD)

The `.github/workflows` module holds the CI/CD orchestration layer for Integration Hub, currently exposing a single active workflow named `build-integration-hub` that delegates image packaging and artifact publishing to a centralized reusable workflow in the `Accenture-NEU/312826_ci-cd` repository. The module carries zero fan-in and zero fan-out within this codebase because GitHub Actions workflows are executed by the CI platform rather than imported by application code, making this a true leaf module in the dependency graph. The archived file `integrationhub.yml.old` documents a previous combined build-and-deploy strategy to EKS that has since been superseded by the current separation of concerns, where `build-integration-hub.yml` calls `py-build-publish.yml@dev` for artifact creation and a separate deployment workflow (`py-k8s-build-deploy.yml@dev`) handles the Kubernetes rollout.

This isolation means the workflows have no coupling to application modules, but they carry external dependencies on two collaborator workflows in the shared CI/CD repository, introducing a fan-out of 2 at the infrastructure level. Engineers modifying build or publish logic will need to coordinate changes across repositories, as the reusable workflows define the contract for Docker image tagging, S3 paths, and ECR registry endpoints. The public surface is minimal by design—one named workflow—because the entry point for all CI triggers is `build-integration-hub.yml`, which then fans out to the external automation.

For the complete file listing and individual workflow purposes, consult the **Codebase Guide** entry for `.github/workflows`.

_Domain hint: `CI/CD infrastructure for Integration Hub deployment`_

## Responsibility

Defines GitHub Actions CI/CD workflow configuration for the Integration Hub application. The active workflow (`build-integration-hub.yml`) delegates to a reusable external Python build/publish workflow (`Accenture-NEU/312826_ci-cd/.github/workflows/py-build-publish.yml@dev`) to build Docker images, package Kubernetes manifests, and publish artifacts to AWS ECR and S3. An archived legacy workflow (`integrationhub.yml.old`) previously handled combined build-and-deploy to EKS but has been superseded. This module is isolated with no in-repo code dependencies.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 1 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `build-integration-hub workflow`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `.github/workflows/build-integration-hub.yml` | GitHub Actions workflow configuration that orchestrates the build and publish process for the Int… | `build-integration-hub workflow` |
| `.github/workflows/integrationhub.yml.old` | Legacy GitHub Actions workflow configuration for building, testing, and deploying the Integration… | `reinvention-ai/integration-hub`, `k8s-namespace: integration-hub` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/github__workflows.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

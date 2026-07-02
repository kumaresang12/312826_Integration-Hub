# Module — `.github/workflows` (LLD)

The `.github/workflows` module holds the repository's GitHub Actions entrypoint, exposing a single workflow file `integrationhub.yml` as its public surface. This workflow triggers on pull requests and pushes to specific branches, then delegates all build, test, and Kubernetes deployment logic to an external reusable workflow (`py-k8s-build-deploy.yml` in the `Accenture-NEU/312826_ci-cd` repository). The delegation strategy keeps this module lean but creates a hard dependency on infrastructure living outside the codebase, meaning changes to secrets, environment variables, or EKS cluster configuration must be synchronized with the external workflow contract.

With zero fan-in and zero fan-out within the repository's code dependency graph, `.github/workflows` is fully isolated from the application modules—no source file imports it, and it imports no source file. This is expected for pipeline configuration, but it does mean that schema drift between the reusable workflow's input parameters and the actual deployment environment can surface only at runtime in the CI environment, not during local development or static analysis.

Consult the Codebase Guide entry for `.github/workflows` to see the full file listing and the exact branch triggers and secrets this workflow expects.

_Domain hint: `CI/CD pipeline configuration for a Python-based Integration Hub deployed to Kubernetes`_

## Responsibility

Defines the GitHub Actions CI/CD entrypoint for the Integration Hub application. Triggers on pull requests and pushes to designated branches and delegates the actual build, test, and deployment (to AWS ECR/EKS) work to a reusable external workflow `py-k8s-build-deploy.yml`. This module is isolated within the repo's code dependency graph, serving purely as pipeline configuration.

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
| `.github/workflows/integrationhub.yml` | Defines a GitHub Actions workflow that orchestrates the CI/CD pipeline for the Integration Hub ap… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/github__workflows.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

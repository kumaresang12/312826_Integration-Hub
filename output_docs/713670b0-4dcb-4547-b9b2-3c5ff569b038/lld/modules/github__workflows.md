# Module — `.github/workflows` (LLD)

The `.github/workflows` module carries a single workflow definition (`integrationhub.yml`) that orchestrates CI/CD for the Integration Hub application by delegating to a reusable workflow in the `Accenture-NEU/312826_ci-cd` repository. This delegation pattern keeps the repository's build-test-deploy logic centralized in `py-k8s-build-deploy.yml`, which handles AWS ECR image builds and EKS deployments. The module's public surface exports one workflow file, and its sole collaborator is the remote reusable workflow path.

With zero fan-in and zero fan-out, this module sits entirely outside the code dependency graph—workflow YAML does not participate in Python import resolution. No application modules depend on it, and it depends on no application modules. This isolation is expected for CI/CD automation, which consumes source code as an artifact rather than importing it as a library. For teams onboarding or debugging deployment pipelines, the workflow file itself is the primary touchpoint, and changes ripple only through the remote reusable workflow contract.

For a complete file listing and additional context, see the **Codebase Guide** entry for `.github/workflows`.

_Domain hint: `CI/CD automation and deployment orchestration for the Integration Hub`_

## Responsibility

Defines the GitHub Actions CI/CD workflow for the Integration Hub application by delegating to a reusable workflow (`py-k8s-build-deploy.yml`) hosted in the `Accenture-NEU/312826_ci-cd` repository, which handles building, testing, and deploying the app to AWS ECR and EKS. This module is isolated in the code dependency graph as it consists solely of workflow configuration rather than importable code.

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
| `.github/workflows/integrationhub.yml` | Defines a GitHub Actions workflow for the Integration Hub application that orchestrates continuou… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/github__workflows.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

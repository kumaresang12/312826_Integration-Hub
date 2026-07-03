# Module — `.github/workflows` (LLD)

The `.github/workflows` module holds a single workflow file, `integrationhub.yml`, which serves as the repository's composition root for continuous delivery. This workflow listens for repository events—push to main, pull request activity, or manual dispatch—and immediately delegates to a centralized reusable workflow, `py-k8s-build-deploy.yml`, maintained in `Accenture-NEU/312826_ci-cd`. By design, it carries no build or deployment logic itself; instead it parameterizes the shared pipeline with environment-specific values (AWS ECR registry URIs, EKS cluster names, Kubernetes namespaces) and lets the external orchestrator handle image assembly, vulnerability scanning, and Helm chart application.

The module exhibits zero fan-in and zero fan-out at the Python module level because GitHub Actions YAML sits outside the runtime dependency graph. Its sole collaborator is the reusable workflow path, which represents an inter-repository coupling point: changes to the shared pipeline contract or input schema will ripple back to `integrationhub.yml`. This arrangement keeps deployment conventions centralized across multiple services but introduces a trust boundary—teams inheriting `py-k8s-build-deploy.yml` must accept its assumptions about ECR authentication, EKS access, and Helm release naming.

For the file-level breakdown and change history of `integrationhub.yml`, see the Codebase Guide entry for `.github/workflows`.

_Domain hint: `DevOps / CI-CD automation for the Integration Hub service`_

## Responsibility

Defines the GitHub Actions CI/CD entry-point workflow for the Integration Hub application. It triggers on repository events and delegates the actual build, test, container image publish to AWS ECR, and deployment to AWS EKS steps to a shared reusable workflow (`py-k8s-build-deploy.yml`) hosted in `Accenture-NEU/312826_ci-cd`, parameterized per environment.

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
| `.github/workflows/integrationhub.yml` | This GitHub Actions workflow file orchestrates the CI/CD pipeline for the Integration Hub applica… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/github__workflows.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

# Module — `.github/workflows` (LLD)

The `.github/workflows` module defines the operational entry point for this repository's CI/CD lifecycle, exposing a single workflow file `integrationhub.yml` that orchestrates Docker image builds, test execution, ECR pushes, and EKS deployments. It operates with zero fan-in and zero fan-out because GitHub Actions configuration files sit outside the code dependency graph—they consume artifacts but are never imported by application modules. Rather than inline the pipeline logic, `integrationhub.yml` delegates to a reusable workflow `py-k8s-build-deploy.yml` hosted in the `Accenture-NEU/312826_ci-cd` repository, coupling this deployment pipeline to shared organizational CI infrastructure and introducing external dependencies on AWS ECR and AWS EKS.

This isolation means the module cannot introduce layering violations or cyclic dependencies within the codebase, but it also means changes to the reusable workflow or AWS service contracts will ripple into deployment behavior without surfacing in static analysis. The single-file public surface keeps the operational contract narrow, yet the reliance on an external repository for the actual build/deploy steps means engineers troubleshooting pipeline failures must context-switch to the `312826_ci-cd` repo to trace execution logic. For a complete file inventory and change history within this module, consult the Codebase Guide entry for `.github/workflows`.

_Domain hint: `DevOps / CI-CD pipeline automation`_

## Responsibility

Defines the GitHub Actions CI/CD pipeline for the Integration Hub application, orchestrating Docker image builds, tests, AWS ECR image pushes, and EKS deployments by delegating to a reusable `py-k8s-build-deploy.yml` workflow hosted in the `Accenture-NEU/312826_ci-cd` repository. This module is isolated within the code dependency graph (it is configuration, not code) and serves as the operational entry point that ties the repository's build/deploy lifecycle to shared organizational CI infrastructure and AWS cloud targets.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 1 symbol(s) |
| Collaborators | 3 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `integrationhub.yml`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `.github/workflows/integrationhub.yml` | GitHub Actions workflow configuration file that orchestrates CI/CD pipeline for the Integration H… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/github__workflows.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

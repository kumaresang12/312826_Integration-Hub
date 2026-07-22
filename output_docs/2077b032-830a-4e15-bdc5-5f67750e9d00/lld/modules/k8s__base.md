# Module — `k8s/base` (LLD)

The `k8s/base` directory establishes the canonical Kustomize base overlay for deploying the integration-hub API service into any Kubernetes cluster. Its public surface comprises ten discrete resources—`Namespace/integration-hub`, `Deployment/integration-hub`, `Service/integration-hub`, `Ingress/integration-hub`, `ConfigMap/integration-hub-config`, `Secret/integration-hub-secrets`, `ServiceAccount/integration-hub`, `HorizontalPodAutoscaler/integration-hub`, and a `PodDisruptionBudget`—all aggregated under `kustomization.yaml`. These manifests pre-wire autoscaling thresholds, ingress routing through nginx, and Prometheus scrape annotations so that environment-specific overlays inherit production-grade high-availability primitives without duplication.

This module exhibits zero fan-in and zero fan-out at the source level; its collaborators (Kustomize overlays, the integration-hub container image, nginx ingress controller, Prometheus) interact at deploy time rather than through code imports. Consequently the `k8s/base` manifests remain decoupled from application logic, changing only when infrastructure requirements—new resource limits in `deployment.yaml`, updated HPA targets in `hpa.yaml`—demand it. The namespace boundary and PodDisruptionBudget ensure workload isolation and resilience during rolling updates or cluster maintenance.

For the complete file inventory and per-manifest purpose summaries, consult the **Codebase Guide** entry for `k8s/base`.

_Domain hint: `Kubernetes deployment / infrastructure-as-code for the integration-hub API service`_

## Responsibility

Provides the base Kustomize overlay of Kubernetes manifests for deploying the integration-hub API service. It bundles all core resources — Namespace, Deployment, Service, Ingress, ConfigMap, Secret, ServiceAccount, HorizontalPodAutoscaler, and PodDisruptionBudget — under a single `kustomization.yaml` so environment-specific overlays can consume this base to install the integration-hub into a Kubernetes cluster with autoscaling, high-availability, ingress routing, and Prometheus scraping preconfigured. The module is isolated in the dependency graph (no code fan-in/out); it is consumed at deploy time by Kustomize/kubectl rather than by other source modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 10 |
| Public surface | 10 symbol(s) |
| Collaborators | 4 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `namespace: integration-hub`
- `Deployment/integration-hub`
- `Service/integration-hub`
- `Ingress/integration-hub`
- `ConfigMap/integration-hub-config`
- `Secret/integration-hub-secrets`
- `ServiceAccount/integration-hub`
- `HorizontalPodAutoscaler/integration-hub`
- `PodDisruptionBudget (integration-hub API)`
- `kustomization.yaml`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/base/configmap.yaml` | Defines a Kubernetes ConfigMap resource that stores environment variables and configuration setti… | `integration-hub-config` |
| `k8s/base/deployment.yaml` | Defines a Kubernetes Deployment manifest for the integration-hub API service, configuring contain… | `Deployment/integration-hub` |
| `k8s/base/hpa.yaml` | Defines a Kubernetes HorizontalPodAutoscaler resource that automatically scales the integration-h… | `HorizontalPodAutoscaler integration-hub` |
| `k8s/base/ingress.yaml` | Defines a Kubernetes Ingress resource named 'integration-hub' that routes HTTP traffic to the int… | `integration-hub` |
| `k8s/base/kustomization.yaml` | Defines a Kustomize configuration for the integration-hub application, aggregating Kubernetes res… | `namespace: integration-hub`, `commonLabels`, `images` |
| `k8s/base/namespace.yaml` | Defines a Kubernetes Namespace resource for the integration-hub application with standard Kuberne… | `integration-hub` |
| `k8s/base/pdb.yaml` | Defines a Kubernetes PodDisruptionBudget resource for the integration-hub API component to ensure… | `PodDisruptionBudget` |
| `k8s/base/secret.yaml` | Defines a Kubernetes Secret resource named 'integration-hub-secrets' that stores sensitive config… | `integration-hub-secrets` |
| `k8s/base/service.yaml` | Defines a Kubernetes Service resource that exposes the integration-hub API on port 8000 within th… | `integration-hub` |
| `k8s/base/serviceaccount.yaml` | Defines a Kubernetes ServiceAccount resource for the integration-hub application, providing an id… | `integration-hub ServiceAccount` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/k8s__base.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

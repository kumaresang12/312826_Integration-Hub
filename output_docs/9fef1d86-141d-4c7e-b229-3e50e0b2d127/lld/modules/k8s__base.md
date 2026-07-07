# Module — `k8s/base` (LLD)

The `k8s/base` directory assembles the canonical Kustomize base for the integration-hub API service, exporting ten Kubernetes resources—Namespace, ServiceAccount, ConfigMap, Secret, Deployment, Service, Ingress, HorizontalPodAutoscaler, and PodDisruptionBudget—tied together by `kustomization.yaml`. This module sits at zero fan-in and zero fan-out within the codebase graph because Kustomize overlays consume it declaratively at deployment time rather than through compile-time imports; the substrate collaborators (nginx Ingress, Prometheus, Keycloak, LiteLLM) are runtime dependencies wired via annotations, environment variables, and secret references inside `deployment.yaml` and `configmap.yaml`. The public surface declares workload topology (2–10 replicas, pod anti-affinity, resource requests), external exposure (Ingress route), autoscaling triggers (CPU and memory thresholds in `hpa.yaml`), and availability policy (PodDisruptionBudget allowing one unavailable pod), making this module the authoritative definition of what "running integration-hub" means in any cluster.

Because no source modules depend on `k8s/base`, changes here propagate only to downstream Kustomize overlays (dev, staging, production) that patch these manifests for environment-specific concerns. The module is well-scoped: every YAML artifact declares exactly one resource kind, and the aggregating `kustomization.yaml` maintains the single entry point for composition. For the complete file inventory and individual manifest purposes, consult the **Codebase Guide** entry for `k8s/base`.

_Domain hint: `Kubernetes deployment / infrastructure-as-code for an integration-hub API service`_

## Responsibility

Provides the base Kustomize manifest set for deploying the integration-hub application to Kubernetes. It bundles all core resources — Namespace, ServiceAccount, ConfigMap, Secret, Deployment, Service, Ingress, HorizontalPodAutoscaler, and PodDisruptionBudget — under a single `kustomization.yaml` so downstream overlays can compose environment-specific deployments. It defines runtime configuration (env vars, secrets), workload topology (replicas, resource limits, pod anti-affinity), external exposure via nginx Ingress, autoscaling between 2–10 replicas on CPU/memory, availability guarantees during voluntary disruptions, and Prometheus scrape annotations for observability. As an isolated module (no fan-in/fan-out in the graph), it is consumed by Kustomize overlays rather than by other source modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 10 |
| Public surface | 10 symbol(s) |
| Collaborators | 5 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `namespace/integration-hub`
- `Deployment/integration-hub`
- `Service/integration-hub`
- `Ingress/integration-hub`
- `ConfigMap/integration-hub-config`
- `Secret/integration-hub-secrets`
- `ServiceAccount/integration-hub`
- `HorizontalPodAutoscaler/integration-hub`
- `PodDisruptionBudget/integration-hub`
- `kustomization.yaml`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/base/configmap.yaml` | Defines a Kubernetes ConfigMap resource that stores environment configuration data for the integr… | `integration-hub-config` |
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

# Module — `k8s` (LLD)

The `k8s` directory stands as a **leaf module** in the dependency graph with zero fan-in and zero fan-out—it holds eight Kubernetes manifest files orchestrated through a `Kustomization` rather than application code that other modules would import. Its responsibility is to provide the complete deployment footprint for the integration-hub API service: the `integration-hub Namespace`, `ServiceAccount`, `integration-hub-config ConfigMap` (carrying model settings, auth endpoints, and service URLs), `integration-hub-secrets Secret` (housing database credentials, Keycloak client secrets, and LiteLLM API keys), a `Deployment` manifest with replica and resource-limit policy, a `Service` exposing port 8000 with Prometheus scraping annotations, and an `Ingress` that routes external traffic to `/riai/integration-hub` through nginx with rate-limiting and timeout directives.

Because this module exports Kubernetes resources rather than programmatic symbols, no other module in the codebase depends on it—the coupling flows from cluster tooling (kubectl, ArgoCD, or CI pipelines) that consume the YAML. The public surface of eight distinct manifests reflects the standard layering of Kubernetes workload configuration: identity, secrets, config, compute, networking, and ingress. Developers modifying environment variables, replica counts, or ingress paths will find all changes localized to `configmap.yml`, `deployment.yml`, and `ingress.yml` respectively, with no risk of cascading import breakage.

Consult the **Codebase Guide entry for `k8s`** to see the full file inventory and per-manifest purpose statements, which detail field semantics and cross-references to the application's runtime expectations.

_Domain hint: `Kubernetes deployment / infrastructure-as-code for the integration-hub API service`_

## Responsibility

Provides the complete Kubernetes deployment manifests for the integration-hub application, composed via Kustomize. Defines all cluster resources required to run the service: Namespace, ServiceAccount, ConfigMap (model settings, auth, service URLs), Secret (DB credentials, Keycloak client secrets, LiteLLM API keys), Deployment (replicas, resource limits, scheduling), Service (ClusterIP on port 8000 with Prometheus scraping), and Ingress (nginx-based external exposure at '/riai/integration-hub' with rate limiting and timeouts). This module is isolated in the dependency graph as it contains infrastructure-as-code YAML rather than application code.

## At a glance

| Dimension | Value |
|---|---|
| Files | 8 |
| Public surface | 8 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `integration-hub Namespace`
- `integration-hub ServiceAccount`
- `integration-hub-config ConfigMap`
- `integration-hub-secrets Secret`
- `integration-hub Deployment`
- `integration-hub Service`
- `integration-hub Ingress`
- `Kustomization`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/configmap.yml` | Defines a Kubernetes ConfigMap resource that provides environment configuration for the integrati… | `integration-hub-config` |
| `k8s/deployment.yml` | Defines a Kubernetes Deployment manifest for the integration-hub API service, specifying replica… | `integration-hub Deployment` |
| `k8s/ingress.yml` | Defines a Kubernetes Ingress resource to expose the integration-hub service externally. Configure… | `integration-hub` |
| `k8s/kustomization.yml` | Defines a Kustomize configuration manifest that orchestrates the deployment of integration-hub Ku… | `Kustomization` |
| `k8s/namespace.yml` | Defines a Kubernetes Namespace resource for the integration-hub application. This file configures… | `integration-hub` |
| `k8s/secret.yml` | Defines a Kubernetes Secret resource named 'integration-hub-secrets' that stores sensitive config… | `integration-hub-secrets` |
| `k8s/service.yml` | Defines a Kubernetes Service resource to expose the integration-hub API on port 8000 with Cluster… | `integration-hub` |
| `k8s/serviceaccount.yml` | Defines a Kubernetes ServiceAccount resource named 'integration-hub' in the 'integration-hub' nam… | `integration-hub ServiceAccount` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/k8s.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

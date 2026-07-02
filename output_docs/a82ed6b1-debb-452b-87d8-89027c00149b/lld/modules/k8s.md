# Module — `k8s` (LLD)

The `k8s` directory holds the complete Kubernetes deployment topology for the integration-hub service, assembled via Kustomize and targeting an NGINX-fronted cluster with Prometheus monitoring. Its public surface comprises eight declarative resources: an `integration-hub` Namespace for isolation, a ServiceAccount for pod identity, a ConfigMap (`integration-hub-config`) carrying environment variables for Python runtime, skills, models, auth backends (Keycloak), document API endpoints, Redis, and LiteLLM, a Secret (`integration-hub-secrets`) for database credentials and API keys, a four-replica Deployment pulling `reinvention-ai/integration-hub:latest` with resource limits and anti-affinity rules, a ClusterIP Service exposing port 8000 with Prometheus scrape annotations, and an Ingress routing the `/riai/integration-hub` path through NGINX. The `kustomization.yml` weaves these manifests together with common labels and metadata.

This module sits outside the application dependency graph—fan-in and fan-out are both zero because infrastructure YAML is consumed by `kubectl` and the CI/CD pipeline, not by Python source modules. Its collaborators are the Kubernetes API server, the NGINX ingress controller, Prometheus for metrics scraping, the container image hosted at `reinvention-ai/integration-hub`, and Kustomize for manifest composition. No other module in the codebase references `k8s`; conversely, `k8s` references no application code, making it a pure deployment leaf.

For the complete file inventory—including `deployment.yml`, `configmap.yml`, `secret.yml`, `ingress.yml`, `service.yml`, `namespace.yml`, `serviceaccount.yml`, and `kustomization.yml`—consult the Codebase Guide entry for this module.

_Domain hint: `DevOps / Kubernetes deployment infrastructure for an AI integration hub service`_

## Responsibility

Provides the Kubernetes deployment manifests for the integration-hub application, assembled via Kustomize. It defines the full runtime topology: an isolated `integration-hub` Namespace, a `ServiceAccount` for pod identity, a `ConfigMap` (`integration-hub-config`) holding non-sensitive environment settings (Python, skills, models, auth, document API, Keycloak, executor, agentic mode, Redis, LiteLLM), a `Secret` (`integration-hub-secrets`) for DB connection strings, auth secrets, and API keys, a 4-replica `Deployment` running `reinvention-ai/integration-hub:latest` with resource limits and scheduling rules, a `ClusterIP` `Service` exposing port 8000 with Prometheus scrape annotations, and an NGINX `Ingress` routing `/riai/integration-hub` to the service. The `kustomization.yml` stitches these together with common labels. This module is isolated in the code graph — it is infrastructure configuration consumed by the Kubernetes cluster / CI-CD pipeline rather than by other source modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 8 |
| Public surface | 8 symbol(s) |
| Collaborators | 5 |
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
| `k8s/configmap.yml` | Defines a Kubernetes ConfigMap resource named 'integration-hub-config' that stores environment co… | `integration-hub-config` |
| `k8s/deployment.yml` | Defines a Kubernetes Deployment manifest for the integration-hub API service, specifying containe… | `integration-hub Deployment` |
| `k8s/ingress.yml` | Defines a Kubernetes Ingress resource named 'integration-hub' that routes HTTP traffic with path… | `integration-hub Ingress resource` |
| `k8s/kustomization.yml` | Defines a Kustomize configuration that assembles multiple Kubernetes resources for the integratio… | `Kustomization` |
| `k8s/namespace.yml` | Defines a Kubernetes Namespace resource for the integration-hub application. This provides an iso… | `integration-hub` |
| `k8s/secret.yml` | Defines a Kubernetes Secret resource named 'integration-hub-secrets' that stores sensitive config… | `integration-hub-secrets` |
| `k8s/service.yml` | Defines a Kubernetes Service resource that exposes the integration-hub API pods via ClusterIP on… | `integration-hub`, `http port 8000` |
| `k8s/serviceaccount.yml` | Defines a Kubernetes ServiceAccount resource named 'integration-hub' in the 'integration-hub' nam… | `integration-hub ServiceAccount` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/k8s.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

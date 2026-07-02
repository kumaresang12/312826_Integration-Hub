# Module — `k8s`

_Domain hint: `DevOps / Kubernetes deployment infrastructure for an AI integration hub service`_

## Responsibility

Provides the Kubernetes deployment manifests for the integration-hub application, assembled via Kustomize. It defines the full runtime topology: an isolated `integration-hub` Namespace, a `ServiceAccount` for pod identity, a `ConfigMap` (`integration-hub-config`) holding non-sensitive environment settings (Python, skills, models, auth, document API, Keycloak, executor, agentic mode, Redis, LiteLLM), a `Secret` (`integration-hub-secrets`) for DB connection strings, auth secrets, and API keys, a 4-replica `Deployment` running `reinvention-ai/integration-hub:latest` with resource limits and scheduling rules, a `ClusterIP` `Service` exposing port 8000 with Prometheus scrape annotations, and an NGINX `Ingress` routing `/riai/integration-hub` to the service. The `kustomization.yml` stitches these together with common labels. This module is isolated in the code graph — it is infrastructure configuration consumed by the Kubernetes cluster / CI-CD pipeline rather than by other source modules.

## Public surface

- `integration-hub Namespace`
- `integration-hub ServiceAccount`
- `integration-hub-config ConfigMap`
- `integration-hub-secrets Secret`
- `integration-hub Deployment`
- `integration-hub Service`
- `integration-hub Ingress`
- `Kustomization`

## Collaborators

- `Kubernetes API`
- `NGINX ingress controller`
- `Prometheus`
- `reinvention-ai/integration-hub container image`
- `Kustomize`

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

See also: [Modules index](index.md) — every module in this run.

# Module — `k8s`

_Domain hint: `Kubernetes deployment / infrastructure-as-code for the integration-hub API service`_

## Responsibility

Provides the complete Kubernetes deployment manifests for the integration-hub application, composed via Kustomize. Defines all cluster resources required to run the service: Namespace, ServiceAccount, ConfigMap (model settings, auth, service URLs), Secret (DB credentials, Keycloak client secrets, LiteLLM API keys), Deployment (replicas, resource limits, scheduling), Service (ClusterIP on port 8000 with Prometheus scraping), and Ingress (nginx-based external exposure at '/riai/integration-hub' with rate limiting and timeouts). This module is isolated in the dependency graph as it contains infrastructure-as-code YAML rather than application code.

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

See also: [Modules index](index.md) — every module in this run.

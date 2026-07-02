# Module — `k8s`

_Domain hint: `Deployment / infrastructure configuration for the integration-hub service`_

## Responsibility

Provides the Kubernetes deployment manifests for the integration-hub application, bundled via Kustomize. Defines the full runtime topology: a dedicated `namespace`, a `ServiceAccount` for pod identity, a `ConfigMap` and `Secret` for environment/config and credentials (DB, Keycloak, LiteLLM), a `Deployment` running 4 replicas of the API with rolling updates and anti-affinity, a ClusterIP `Service` exposing port 8000 with Prometheus scrape annotations, and an nginx `Ingress` for external HTTP routing. This module is isolated in the dependency graph — it is infrastructure-as-config consumed by the cluster/CD tooling rather than by other code modules.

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
- `nginx ingress controller`
- `integration-hub container image`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/configmap.yml` | Defines a Kubernetes ConfigMap resource that stores environment configuration data for the integr… | `integration-hub-config` |
| `k8s/deployment.yml` | Defines a Kubernetes Deployment resource for the integration-hub API service, specifying 4 replic… | `integration-hub Deployment` |
| `k8s/ingress.yml` | Defines a Kubernetes Ingress resource named 'integration-hub' that routes HTTP traffic to the int… | `integration-hub` |
| `k8s/kustomization.yml` | Defines a Kustomization configuration for deploying integration-hub Kubernetes resources with sta… | `Kustomization` |
| `k8s/namespace.yml` | Defines a Kubernetes Namespace resource for the integration-hub application with standard Kuberne… | `integration-hub` |
| `k8s/secret.yml` | Defines a Kubernetes Secret resource named 'integration-hub-secrets' that stores sensitive config… | `integration-hub-secrets` |
| `k8s/service.yml` | Defines a Kubernetes Service resource that exposes the integration-hub API on port 8000 within th… | `integration-hub` |
| `k8s/serviceaccount.yml` | Defines a Kubernetes ServiceAccount resource for the integration-hub application, providing an id… | `integration-hub ServiceAccount` |

---

See also: [Modules index](index.md) — every module in this run.

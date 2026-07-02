# Module — `k8s`

_Domain hint: `Kubernetes deployment / infrastructure-as-code for the integration-hub service`_

## Responsibility

Provides the Kubernetes deployment manifests for the `integration-hub` application, packaged as a Kustomize bundle. It defines the full runtime topology in the `integration-hub` namespace: a `Deployment` running 4 replicas of the `reinvention-ai/integration-hub` container (with Temporal worker configuration), a `ClusterIP` `Service` exposing port 8000 with Prometheus scrape annotations, an nginx `Ingress` for external HTTP/HTTPS routing, a `ServiceAccount` for pod identity, a `ConfigMap` for non-sensitive environment configuration, and a `Secret` holding the database connection string, Keycloak OAuth client secret, and LiteLLM API key. The `kustomization.yml` aggregates all these resources for a single-command apply. This module is isolated in the dependency graph (infrastructure-as-config, not imported by code).

## Public surface

- `integration-hub (Namespace)`
- `integration-hub (ServiceAccount)`
- `integration-hub-config (ConfigMap)`
- `integration-hub-secrets (Secret)`
- `integration-hub (Deployment)`
- `integration-hub (Service)`
- `integration-hub (Ingress)`
- `Kustomization`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/configmap.yml` | Defines a Kubernetes ConfigMap resource that stores configuration environment variables for the i… | `integration-hub-config` |
| `k8s/deployment.yml` | Defines a Kubernetes Deployment resource for the integration-hub API service, specifying 4 replic… | `Deployment` |
| `k8s/ingress.yml` | Defines a Kubernetes Ingress resource to route external HTTP/HTTPS traffic to the integration-hub… | `Ingress routing configuration to integration-hub service on http port` |
| `k8s/kustomization.yml` | Defines a Kustomize configuration that orchestrates the deployment of all integration-hub Kuberne… | `Kustomization` |
| `k8s/namespace.yml` | Defines a Kubernetes Namespace resource named 'integration-hub' to provide resource isolation and… | `integration-hub` |
| `k8s/secret.yml` | Defines a Kubernetes Secret resource named 'integration-hub-secrets' that stores sensitive config… | `integration-hub-secrets` |
| `k8s/service.yml` | Defines a Kubernetes Service resource that exposes the integration-hub API on port 8000 as a Clus… | `integration-hub` |
| `k8s/serviceaccount.yml` | Defines a Kubernetes ServiceAccount resource named 'integration-hub' in the 'integration-hub' nam… | `integration-hub` |

---

See also: [Modules index](index.md) — every module in this run.

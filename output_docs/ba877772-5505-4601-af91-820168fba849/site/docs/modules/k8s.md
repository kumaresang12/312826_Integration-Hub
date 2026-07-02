# Module — `k8s`

_Domain hint: `Kubernetes deployment / infrastructure for the integration-hub service`_

## Responsibility

Provides the complete Kubernetes deployment manifests for the integration-hub service, including workload definition (`deployment.yml`), network exposure (`service.yml`, `ingress.yml`), configuration and secrets management (`configmap.yml`, `secret.yml`), identity (`serviceaccount.yml`), logical isolation (`namespace.yml`), and Kustomize-based assembly (`kustomization.yml`). This module is self-contained infrastructure-as-code with no code dependencies on other modules; it packages the runtime deployment topology for the integration-hub API in a Kubernetes cluster.

## Public surface

- `integration-hub Namespace`
- `integration-hub Deployment`
- `integration-hub Service`
- `integration-hub Ingress`
- `integration-hub-config ConfigMap`
- `integration-hub-secrets Secret`
- `integration-hub ServiceAccount`
- `Kustomization`

## Collaborators

- `nginx ingress controller`
- `Prometheus`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/configmap.yml` | This file defines a Kubernetes ConfigMap resource that stores application configuration for the i… | `integration-hub-config` |
| `k8s/deployment.yml` | Defines a Kubernetes Deployment resource for the integration-hub API service, specifying replica… | `integration-hub` |
| `k8s/ingress.yml` | Defines a Kubernetes Ingress resource to route external HTTP/HTTPS traffic to the integration-hub… | `Ingress resource for integration-hub` |
| `k8s/kustomization.yml` | Defines a Kustomize configuration for the integration-hub Kubernetes deployment, specifying the n… | `Kustomization` |
| `k8s/namespace.yml` | Defines a Kubernetes Namespace resource named 'integration-hub' to logically isolate and organize… | `integration-hub` |
| `k8s/secret.yml` | Defines a Kubernetes Secret resource named 'integration-hub-secrets' that stores sensitive config… | `integration-hub-secrets` |
| `k8s/service.yml` | Defines a Kubernetes Service resource to expose the 'integration-hub' application within the clus… | `integration-hub Service`, `port 8000 endpoint` |
| `k8s/serviceaccount.yml` | Defines a Kubernetes ServiceAccount resource named 'integration-hub' within the 'integration-hub'… | `ServiceAccount` |

---

See also: [Modules index](index.md) — every module in this run.

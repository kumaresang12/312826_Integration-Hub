# Module — `k8s`

_Domain hint: `Infrastructure / Kubernetes deployment configuration for an integration-hub API service`_

## Responsibility

Provides the Kubernetes deployment manifests for the integration-hub application, packaging all cluster resources (Namespace, Deployment, Service, Ingress, ConfigMap, Secret, ServiceAccount) via a Kustomize overlay. It defines runtime configuration (Python app settings, Keycloak, Temporal, LiteLLM, database credentials), 4-replica rolling-update deployment topology, in-cluster service exposure on port 8000 with Prometheus scrape annotations, and external NGINX ingress routing with rate limiting. This module is an isolated infrastructure module with no code-level fan-in/fan-out; it is consumed by cluster tooling (kubectl/kustomize) rather than by other source modules.

## Public surface

- `integration-hub (Namespace)`
- `integration-hub (Deployment)`
- `integration-hub-service (Service)`
- `Ingress:integration-hub`
- `integration-hub-config (ConfigMap)`
- `integration-hub-secrets (Secret)`
- `integration-hub (ServiceAccount)`
- `kustomization.yml`

## Collaborators

- `nginx-ingress-controller`
- `Keycloak`
- `Temporal`
- `LiteLLM`
- `Prometheus`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `k8s/configmap.yml` | Defines a Kubernetes ConfigMap resource containing environment configuration variables for the in… | `integration-hub-config` |
| `k8s/deployment.yml` | Defines a Kubernetes Deployment manifest for the integration-hub API service, configuring 4 repli… | `integration-hub` |
| `k8s/ingress.yml` | Defines a Kubernetes Ingress resource that exposes the integration-hub service through NGINX ingr… | `Ingress:integration-hub` |
| `k8s/kustomization.yml` | Defines a Kustomize configuration that assembles Kubernetes resources for the integration-hub app… | `Kustomization manifest with labels and resource references for integration-hub` |
| `k8s/namespace.yml` | Defines a Kubernetes Namespace resource named 'integration-hub' for isolating and organizing appl… | `integration-hub` |
| `k8s/secret.yml` | Defines a Kubernetes Secret resource that stores sensitive configuration data for the integration… | `integration-hub-secrets` |
| `k8s/service.yml` | Defines a Kubernetes Service resource to expose the integration-hub API within the cluster on por… | `integration-hub-service` |
| `k8s/serviceaccount.yml` | Defines a Kubernetes ServiceAccount resource named 'integration-hub' in the 'default' namespace,… | `integration-hub` |

---

See also: [Modules index](index.md) — every module in this run.

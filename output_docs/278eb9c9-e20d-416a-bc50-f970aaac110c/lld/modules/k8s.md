# Module — `k8s` (LLD)

The `k8s` directory provides the complete Kubernetes deployment topology for the integration-hub API service, packaging eight cluster resources—`Namespace`, `Deployment`, `Service`, `Ingress`, `ConfigMap`, `Secret`, `ServiceAccount`, and `kustomization.yml`—into a single Kustomize overlay consumed by kubectl apply pipelines. This module carries zero code-level fan-in or fan-out; it stands entirely outside the source dependency graph and is read only by cluster tooling, not by other modules in the repository. The public surface consists of declarative YAML manifests that wire together external collaborators: `nginx-ingress-controller` for HTTP routing with rate limiting, `Keycloak` and `Temporal` endpoints in `configmap.yml`, `LiteLLM` proxy configuration, and `Prometheus` scrape annotations on the Service resource.

The `Deployment` manifest specifies a four-replica rolling-update strategy and references both `integration-hub-config` (environment variables for Python app settings, Keycloak OAuth, Temporal worker URLs, and database connection strings) and `integration-hub-secrets` (sensitive credentials mounted as environment variables). The `Service` exposes port 8000 in-cluster with Prometheus metadata, while `Ingress:integration-hub` binds the external DNS path to the NGINX controller. Because this module has no dependents and depends on no other source modules, changes here ripple only into the runtime cluster state, not into build or test workflows—making it a true infrastructure leaf with coupling isolated to external platform services.

For the complete file inventory and per-file responsibilities inside `k8s`, consult the **Codebase Guide** entry for this module, which enumerates all eight manifests and their declared resource kinds.

_Domain hint: `Infrastructure / Kubernetes deployment configuration for an integration-hub API service`_

## Responsibility

Provides the Kubernetes deployment manifests for the integration-hub application, packaging all cluster resources (Namespace, Deployment, Service, Ingress, ConfigMap, Secret, ServiceAccount) via a Kustomize overlay. It defines runtime configuration (Python app settings, Keycloak, Temporal, LiteLLM, database credentials), 4-replica rolling-update deployment topology, in-cluster service exposure on port 8000 with Prometheus scrape annotations, and external NGINX ingress routing with rate limiting. This module is an isolated infrastructure module with no code-level fan-in/fan-out; it is consumed by cluster tooling (kubectl/kustomize) rather than by other source modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 8 |
| Public surface | 8 symbol(s) |
| Collaborators | 5 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `integration-hub (Namespace)`
- `integration-hub (Deployment)`
- `integration-hub-service (Service)`
- `Ingress:integration-hub`
- `integration-hub-config (ConfigMap)`
- `integration-hub-secrets (Secret)`
- `integration-hub (ServiceAccount)`
- `kustomization.yml`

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/k8s.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

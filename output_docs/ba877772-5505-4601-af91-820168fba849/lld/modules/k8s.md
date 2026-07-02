# Module — `k8s` (LLD)

The `k8s` directory delivers the full infrastructure-as-code deployment topology for the integration-hub service, exposing eight Kubernetes resources that span workload definition (`integration-hub Deployment`), network ingress (`integration-hub Service`, `integration-hub Ingress`), configuration injection (`integration-hub-config ConfigMap`, `integration-hub-secrets Secret`), identity (`integration-hub ServiceAccount`), namespace isolation (`integration-hub Namespace`), and composition via `Kustomization`. This module has zero fan-in and zero fan-out within the codebase—it depends on no application modules and no application modules depend on it—which establishes it as a pure infrastructure leaf, decoupled from runtime code but tightly coupled to external collaborators: the nginx ingress controller handles HTTP routing, and Prometheus scrapes observability endpoints.

The public surface consists entirely of declarative YAML manifests. No programmatic interface exists; consumers interact by applying these resources to a cluster. The module's self-contained nature simplifies deployment but means changes to container images, configuration keys, or resource limits require editing `deployment.yml` or `configmap.yml` directly, with no type-safety or validation beyond kubectl's admission checks.

For the complete file inventory and purpose annotations—`namespace.yml`, `deployment.yml`, `service.yml`, `ingress.yml`, `configmap.yml`, `secret.yml`, `serviceaccount.yml`, `kustomization.yml`—consult the Codebase Guide entry for `k8s`, which enumerates all eight manifests and their roles in the deployment assembly.

_Domain hint: `Kubernetes deployment / infrastructure for the integration-hub service`_

## Responsibility

Provides the complete Kubernetes deployment manifests for the integration-hub service, including workload definition (`deployment.yml`), network exposure (`service.yml`, `ingress.yml`), configuration and secrets management (`configmap.yml`, `secret.yml`), identity (`serviceaccount.yml`), logical isolation (`namespace.yml`), and Kustomize-based assembly (`kustomization.yml`). This module is self-contained infrastructure-as-code with no code dependencies on other modules; it packages the runtime deployment topology for the integration-hub API in a Kubernetes cluster.

## At a glance

| Dimension | Value |
|---|---|
| Files | 8 |
| Public surface | 8 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `integration-hub Namespace`
- `integration-hub Deployment`
- `integration-hub Service`
- `integration-hub Ingress`
- `integration-hub-config ConfigMap`
- `integration-hub-secrets Secret`
- `integration-hub ServiceAccount`
- `Kustomization`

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/k8s.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

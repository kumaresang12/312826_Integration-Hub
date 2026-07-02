# Module — `k8s` (LLD)

The `k8s` module owns the complete Kubernetes deployment manifests for integration-hub, packaged as a Kustomization. Its responsibility is to declare the runtime topology: the `integration-hub Namespace`, a `ServiceAccount` for pod identity, the `integration-hub-config ConfigMap` and `integration-hub-secrets Secret` for environment variables and credentials (database, Keycloak, LiteLLM), a `Deployment` running four replicas with rolling updates and pod anti-affinity, a ClusterIP `Service` exposing port 8000 with Prometheus scrape annotations, and an nginx `Ingress` for external HTTP routing. The public surface comprises eight distinct Kubernetes resources, each defined in its own YAML file and aggregated by `kustomization.yml`.

This module exhibits zero fan-in and zero fan-out within the codebase dependency graph—it is infrastructure-as-config consumed by cluster operators and CI/CD pipelines, not imported or invoked by other code modules. Its sole external collaborator is the Kubernetes API itself, which reconciles these manifests into live cluster state; the nginx ingress controller processes the Ingress resource, and the `integration-hub container image` (built from other modules) runs as the workload. This isolation is typical for deployment configuration but means the module's correctness and drift from application assumptions must be validated through end-to-end testing rather than compile-time checks.

For the full file inventory and per-file purposes within `k8s`, consult the **Codebase Guide** entry for this module.

_Domain hint: `Deployment / infrastructure configuration for the integration-hub service`_

## Responsibility

Provides the Kubernetes deployment manifests for the integration-hub application, bundled via Kustomize. Defines the full runtime topology: a dedicated `namespace`, a `ServiceAccount` for pod identity, a `ConfigMap` and `Secret` for environment/config and credentials (DB, Keycloak, LiteLLM), a `Deployment` running 4 replicas of the API with rolling updates and anti-affinity, a ClusterIP `Service` exposing port 8000 with Prometheus scrape annotations, and an nginx `Ingress` for external HTTP routing. This module is isolated in the dependency graph — it is infrastructure-as-config consumed by the cluster/CD tooling rather than by other code modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 8 |
| Public surface | 8 symbol(s) |
| Collaborators | 3 |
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
| `k8s/configmap.yml` | Defines a Kubernetes ConfigMap resource that stores environment configuration data for the integr… | `integration-hub-config` |
| `k8s/deployment.yml` | Defines a Kubernetes Deployment resource for the integration-hub API service, specifying 4 replic… | `integration-hub Deployment` |
| `k8s/ingress.yml` | Defines a Kubernetes Ingress resource named 'integration-hub' that routes HTTP traffic to the int… | `integration-hub` |
| `k8s/kustomization.yml` | Defines a Kustomization configuration for deploying integration-hub Kubernetes resources with sta… | `Kustomization` |
| `k8s/namespace.yml` | Defines a Kubernetes Namespace resource for the integration-hub application with standard Kuberne… | `integration-hub` |
| `k8s/secret.yml` | Defines a Kubernetes Secret resource named 'integration-hub-secrets' that stores sensitive config… | `integration-hub-secrets` |
| `k8s/service.yml` | Defines a Kubernetes Service resource that exposes the integration-hub API on port 8000 within th… | `integration-hub` |
| `k8s/serviceaccount.yml` | Defines a Kubernetes ServiceAccount resource for the integration-hub application, providing an id… | `integration-hub ServiceAccount` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/k8s.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

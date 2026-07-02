# Module — `spikes/HUB-006` (LLD)

The `spikes/HUB-006` module carries the responsibility for packaging and deploying a multi-connector integration service that brokers requests to Salesforce, ServiceNow, and Zendesk through a layered security architecture—Connector Gateway, OPA Policy Engine, Threat Validator, Auth Shim, Vault Service, and Response Filter. Its public surface exposes `run_all_tests` and `run_specific_connector` entry points, the `integration-hub` and `integration-hub-test` Docker Compose services, and deployment artifacts (`Dockerfile`, `docker-compose.yml`) that containerize the Python runtime. With zero fan-in, this module functions as an isolated spike environment; no production modules depend on it, reinforcing its role as a proof-of-concept sandbox rather than a reusable component.

The single outbound dependency on `tests` reflects the delegation strategy in `run_tests.py`, which orchestrates test execution by invoking the neighbouring test module rather than embedding test logic directly. This coupling keeps the spike's top-level runner lean, though it does mean that launching tests requires both modules to be present in the deployment context. The module also bundles Mermaid sequence diagrams and draw.io UML documentation that trace request flow through the security layers, offering a static architectural view that complements the live service endpoints.

For the complete file inventory—including `.env.example`, `.dockerignore`, and the architecture diagrams—consult the **Codebase Guide** entry for `spikes/HUB-006`.

_Domain hint: `Enterprise integration / secure connector gateway for third-party SaaS platforms (Salesforce, ServiceNow, Zendesk)`_

## Responsibility

Provides the HUB-006 spike environment for the Integration Hub, packaging a Python-based multi-connector integration service (Salesforce, ServiceNow, Zendesk) with Docker/Docker Compose deployment, environment configuration templates, a top-level test runner (`run_tests.py`) that delegates to the `tests` module, and architecture documentation (Mermaid sequence diagrams and draw.io UML) describing request flow through the Connector Gateway, OPA Policy Engine, Threat Validator, Auth Shim, Vault Service, and Response Filter.

## At a glance

| Dimension | Value |
|---|---|
| Files | 8 |
| Public surface | 7 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 1 module(s) |

## Public surface

- `print_banner`
- `run_all_tests`
- `run_specific_connector`
- `integration-hub service`
- `integration-hub-test service`
- `Dockerfile`
- `docker-compose.yml`

## Depends on

_Modules this one imports from. These are the surfaces this module relies on._

- [`tests`](./tests.md)

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/.dockerignore` | Specifies files and directories to exclude from the Docker build context when building container… | — |
| `spikes/HUB-006/.env.example` | Provides example environment variables for Docker deployment configuration including service port… | — |
| `spikes/HUB-006/.gitignore` | This .gitignore file specifies files and directories that Git should exclude from version control… | — |
| `spikes/HUB-006/Dockerfile` | Defines a Docker image for the Integration Hub application using Python 3.10 slim base, installs… | — |
| `spikes/HUB-006/docker-compose.yml` | Defines Docker Compose configuration for the integration-hub spike (HUB-006), orchestrating the m… | `integration-hub service`, `integration-hub-test service` |
| `spikes/HUB-006/run_tests.py` | This file serves as the main test runner for HUB-006 spike, orchestrating test execution for mult… | `print_banner`, `run_all_tests`, `run_specific_connector` |
| `spikes/HUB-006/sequencediagram.md` | Documentation file containing Mermaid sequence and flowchart diagrams that illustrate the Integra… | — |
| `spikes/HUB-006/shim.drawio` | This file is a UML sequence diagram (draw.io format) that visualizes the architecture and compone… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

# Module — `spikes/HUB-006` (LLD)

The `spikes/HUB-006` module packages and tests the HUB-006 Integration Hub spike, delivering a complete deployment harness with zero fan-in and a single fan-out dependency on `tests`. Its responsibility is to wrap the `hub.integration_hub` service into a Docker image via `Dockerfile` and orchestrate both the hub and a test service through `docker-compose.yml`, while `run_tests.py` drives integration test suites for Salesforce, ServiceNow, and Zendesk connectors against the running system. The `.env.example`, `.dockerignore`, and `.gitignore` files maintain configuration hygiene, and two documentation artifacts—`sequencediagram.md` and `shim.drawio`—capture the request flow across the Integration Hub, Connector Gateway, OPA Policy Engine, Threat Validator, Auth Shim, Vault Service, and Response Filter.

The public surface consists of four deployment and test orchestration artifacts: the `Dockerfile` and `docker-compose.yml` define the containerized runtime, while `run_tests.py` exposes three entry points (`print_banner`, `run_all_tests`, `run_specific_connector`) for programmatic test execution. The module depends only on `tests`, which supplies the connector-level integration test suites; no other modules consume this one, confirming its role as a spike-local deployment boundary rather than a reusable library. This isolation makes sense for a proof-of-concept, though the zero fan-in implies that any migration to production will need to surface these deployment patterns at a higher layer.

For the full file inventory and inline documentation of each artifact, consult the Codebase Guide entry for `spikes/HUB-006`.

_Domain hint: `Enterprise integration / API gateway (Integration Hub connecting Salesforce, ServiceNow, Zendesk with policy, auth, and PII controls)`_

## Responsibility

Provides a Docker-based deployment and testing harness for the HUB-006 Integration Hub spike. It packages the `hub.integration_hub` service via `Dockerfile` and orchestrates it alongside a test service through `docker-compose.yml`, with `.env.example`, `.dockerignore`, and `.gitignore` supporting configuration and hygiene. The `run_tests.py` script drives integration test suites for Salesforce, ServiceNow, and Zendesk connectors (composing the `tests` module) and emits audit reports, while `sequencediagram.md` and `shim.drawio` document the end-to-end request flow across the Integration Hub, Connector Gateway, OPA Policy Engine, Threat Validator, Auth Shim, Vault Service, and Response Filter.

## At a glance

| Dimension | Value |
|---|---|
| Files | 8 |
| Public surface | 4 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 1 module(s) |

## Public surface

- `Dockerfile (Integration Hub image)`
- `docker-compose.yml services: integration-hub, test`
- `run_tests.py: print_banner, run_all_tests, run_specific_connector`
- `.env.example`

## Depends on

_Modules this one imports from. These are the surfaces this module relies on._

- [`tests`](./tests.md)

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/.dockerignore` | This .dockerignore file specifies patterns for files and directories that should be excluded from… | — |
| `spikes/HUB-006/.env.example` | Provides example environment variable configuration for Docker deployment, specifying service por… | — |
| `spikes/HUB-006/.gitignore` | This .gitignore file defines patterns for Git to exclude Python build artifacts, virtual environm… | — |
| `spikes/HUB-006/Dockerfile` | Defines a Docker container image for the Integration Hub service using Python 3.10-slim base. Set… | `Docker image for Integration Hub` |
| `spikes/HUB-006/docker-compose.yml` | Docker Compose configuration file that defines services for an integration hub application, inclu… | `integration-hub`, `test` |
| `spikes/HUB-006/run_tests.py` | This file is a test runner that orchestrates and executes integration tests for multiple connecto… | `print_banner`, `run_all_tests`, `run_specific_connector` |
| `spikes/HUB-006/sequencediagram.md` | This is a Markdown documentation file that describes the complete end-to-end request flow for the… | — |
| `spikes/HUB-006/shim.drawio` | This is a UML sequence diagram file documenting the integration hub shim architecture. It illustr… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

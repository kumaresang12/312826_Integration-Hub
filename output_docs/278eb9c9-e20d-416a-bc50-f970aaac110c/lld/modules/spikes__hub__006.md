# Module — `spikes/HUB-006` (LLD)

The `spikes/HUB-006` module is an experimental Integration Hub prototype that validates connector integrations for Salesforce, ServiceNow, and Zendesk within a containerized architecture enforcing threat validation, PII filtering, and policy evaluation. It exports a five-member public surface—`print_banner`, `run_all_tests`, `run_specific_connector`, plus the `integration-hub` and `integration-hub-test` service definitions—and has zero fan-in (no dependent modules), positioning it as a leaf or demonstration module rather than infrastructure consumed by production code. The single fan-out dependency on `tests` pulls in connector test suites, which `run_tests.py` orchestrates and serializes to JSON audit logs.

The containerization strategy surfaces through `Dockerfile` and `docker-compose.yml`, the latter defining both application and test service variants; `sequencediagram.md` and `shim.drawio` document the request-flow design, showing how threat checks and PII redaction compose into the connector layer. Because this lives under `spikes/`, the coupling pattern is inverted from a typical module: downstream code does not depend on it, and the public surface exists primarily to enable test execution rather than to abstract reusable capabilities. A future reader deciding whether to promote this spike into production infrastructure should note the absence of fan-in—no callers yet assume its contract.

For the full file inventory and per-file purposes within `spikes/HUB-006`, see the **Codebase Guide** entry for this module.

_Domain hint: `Enterprise integration / secure connector hub (Salesforce, ServiceNow, Zendesk) with threat and PII policy enforcement`_

## Responsibility

This module (spike HUB-006) is an experimental Integration Hub prototype that provides containerized infrastructure and a test harness for validating multiple external connector integrations (Salesforce, ServiceNow, Zendesk). It packages the application via `Dockerfile` and `docker-compose.yml` (defining `integration-hub` and `integration-hub-test` services), documents the request-flow architecture (threat validation, PII filtering, policy evaluation) via `sequencediagram.md` and `shim.drawio`, and orchestrates connector test execution through `run_tests.py`, which composes suites from the `tests` module and exports audit events to JSON.

## At a glance

| Dimension | Value |
|---|---|
| Files | 10 |
| Public surface | 5 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 1 module(s) |

## Public surface

- `print_banner`
- `run_all_tests`
- `run_specific_connector`
- `integration-hub`
- `integration-hub-test`

## Depends on

_Modules this one imports from. These are the surfaces this module relies on._

- [`tests`](./tests.md)

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/.dockerignore` | Defines patterns for files and directories that should be excluded from the Docker build context… | — |
| `spikes/HUB-006/.env.example` | Provides an example environment variable configuration file template for Docker deployment of the… | — |
| `spikes/HUB-006/.gitignore` | Specifies files and directories to exclude from Git version control for the Integration Hub proje… | — |
| `spikes/HUB-006/Dockerfile` | Defines a Docker container image for the Integration Hub application. It sets up a Python 3.10-sl… | — |
| `spikes/HUB-006/README.md` | This is a README file for spike HUB-006, likely documenting an experimental or investigative task… | — |
| `spikes/HUB-006/docker-compose.yml` | Defines Docker Compose configuration for the integration-hub application, orchestrating a main se… | `integration-hub`, `integration-hub-test` |
| `spikes/HUB-006/requirements.txt` | Specifies Python package dependencies and their versions for the HUB-006 spike project. This requ… | — |
| `spikes/HUB-006/run_tests.py` | This file serves as a test runner for multiple connector test suites (Salesforce, ServiceNow, Zen… | `print_banner`, `run_all_tests`, `run_specific_connector` |
| `spikes/HUB-006/sequencediagram.md` | This is a documentation file that describes the Integration Hub system's request flow architectur… | — |
| `spikes/HUB-006/shim.drawio` | This file is a diagram (draw.io format) documenting the architectural interaction flow for a secu… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

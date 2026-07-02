# Module — `spikes/HUB-001`

_Domain hint: `Workflow orchestration infrastructure spike (multi-tenant Temporal deployment)`_

## Responsibility

Standalone spike project (HUB-001) that prototypes a multi-tenant Temporal workflow orchestration environment, providing Docker Compose infrastructure (Temporal server, UI, Postgres, per-tenant workers), namespace registration tooling, and documentation/verification artifacts for acceptance criteria such as pod failure recovery, tenant isolation, and concurrent workflow performance. It is an isolated module with no code-level fan-in or fan-out to the rest of the repository.

## Public surface

- `docker-compose-temporal.yaml`
- `register-namespaces.ps1`
- `README.md`
- `IMPLEMENTATION_VERIFICATION.md`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/.gitignore` | Specifies files and directories to exclude from version control for the HUB-001 spike project, in… | — |
| `spikes/HUB-001/IMPLEMENTATION_VERIFICATION.md` | Documents comprehensive verification and testing results for HUB-001 acceptance criteria, includi… | `verification evidence per acceptance criterion`, `workflow status metrics`, `resource configuration details`, … (+1) |
| `spikes/HUB-001/README.md` | Documents the HUB-001 spike project with comprehensive setup, deployment, and testing instruction… | `quick start instructions`, `acceptance criteria verification steps`, `journey worker commands`, … (+1) |
| `spikes/HUB-001/docker-compose-temporal.yaml` | Defines a Docker Compose configuration for orchestrating a local Temporal workflow environment. I… | — |
| `spikes/HUB-001/register-namespaces.ps1` | PowerShell script that registers Temporal tenant namespaces by executing tctl commands within the… | — |

---

See also: [Modules index](index.md) — every module in this run.

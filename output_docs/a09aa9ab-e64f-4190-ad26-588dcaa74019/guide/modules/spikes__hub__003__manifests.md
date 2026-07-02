# Module — `spikes/HUB-003/manifests`

_Domain hint: `Workflow/journey orchestration (CI/CD pipeline manifests)`_

## Responsibility

Provides example JSON journey manifests for the HUB-003 spike, illustrating four canonical workflow topologies: linear pipelines (`linear_example.json`), conditional branching (`branching_example.json`), human-in-the-loop approvals (`hitl_example.json`), and retry/looping constructs (`looping_example.json`). These manifests serve as reference fixtures or specification samples for a journey/workflow orchestration engine, defining step sequences, error handling, timeouts, artifacts, and control-flow patterns. As an isolated module with no code dependencies, it acts purely as declarative test/demo data.

## Public surface

- `branching_example.json`
- `hitl_example.json`
- `linear_example.json`
- `looping_example.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/manifests/branching_example.json` | This file is a JSON manifest that defines a branching workflow journey. It specifies a process th… | `branching journey manifest data` |
| `spikes/HUB-003/manifests/hitl_example.json` | Defines a JSON manifest for a human-in-the-loop (HITL) deployment journey that requires manual ap… | `hitl journey manifest data` |
| `spikes/HUB-003/manifests/linear_example.json` | This JSON manifest file defines a linear workflow journey that orchestrates a sequence of steps:… | `linear journey manifest data` |
| `spikes/HUB-003/manifests/looping_example.json` | This JSON manifest file defines a looping journey configuration that implements a retry mechanism… | `looping journey manifest data` |

---

See also: [Modules index](index.md) — every module in this run.

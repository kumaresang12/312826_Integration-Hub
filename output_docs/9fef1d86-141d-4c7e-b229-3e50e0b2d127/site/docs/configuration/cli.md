# CLI — code-analyser-repo-afbcz2pr

**19 flag(s)** across 1 command(s). Each section is one command; options and arguments are listed separately so it's clear which inputs are required positional values and which are optional `--`-style switches.

## `argparse (module-level)`

_Framework: argparse_

### Arguments

| Name | Type | Required | Help | Source |
|---|---|---|---|---|
| `compiled_journey` | — | ✓ | Path to compiled journey JSON file | `spikes/HUB-003/temporal_executor/run_executor.py:47` |

### Options

| Flag | Type | Default | Required | Help | Source |
|---|---|---|---|---|---|
| `--compiled-json` | — | — | ✓ | Path to compiled journey JSON | `spikes/HUB-001/backend/run_journey.py:22` |
| `--host` | — | `"localhost"` |   | Temporal host | `spikes/HUB-001/backend/run_journey.py:25` |
| `--host` | — | `"localhost"` |   | Temporal server host | `spikes/HUB-003/temporal_executor/run_executor.py:40` |
| `--host` | — | `"localhost"` |   | Temporal server host | `spikes/HUB-003/temporal_executor/run_executor.py:48` |
| `--namespace` | — | `"default"` |   | Temporal namespace | `spikes/HUB-001/backend/run_journey.py:27` |
| `--namespace` | — | `"default"` |   | Temporal namespace | `spikes/HUB-003/temporal_executor/run_executor.py:42` |
| `--namespace` | — | `"default"` |   | Temporal namespace | `spikes/HUB-003/temporal_executor/run_executor.py:50` |
| `--port` | int | `7233` |   | Temporal port | `spikes/HUB-001/backend/run_journey.py:26` |
| `--port` | int | `7233` |   | Temporal server port | `spikes/HUB-003/temporal_executor/run_executor.py:41` |
| `--port` | int | `7233` |   | Temporal server port | `spikes/HUB-003/temporal_executor/run_executor.py:49` |
| `--task-queue` | — | `"journey-executor"` |   | Task queue | `spikes/HUB-001/backend/run_journey.py:28` |
| `--task-queue` | — | `"journey-executor"` |   | Task queue name | `spikes/HUB-003/temporal_executor/run_executor.py:43` |
| `--task-queue` | — | `"journey-executor"` |   | Task queue name | `spikes/HUB-003/temporal_executor/run_executor.py:51` |
| `--tenant-id` | — | `None` |   | Tenant ID (default: default) | `spikes/HUB-001/backend/run_journey.py:23` |
| `--trace-id` | — | `None` |   | Trace ID (default: derived from workflow) | `spikes/HUB-001/backend/run_journey.py:24` |
| `--wait` | — | — |   | Wait for result and print it | `spikes/HUB-001/backend/run_journey.py:30` |
| `--workflow-id` | — | `None` |   | Workflow ID (default: journey-{id}) | `spikes/HUB-001/backend/run_journey.py:29` |
| `--workflow-id` | — | — |   | Custom workflow ID | `spikes/HUB-003/temporal_executor/run_executor.py:52` |


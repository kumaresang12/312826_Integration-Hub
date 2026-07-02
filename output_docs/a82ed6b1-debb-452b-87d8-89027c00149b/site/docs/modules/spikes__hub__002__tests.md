# Module — `spikes/HUB-002/tests`

_Domain hint: `MCP server integration/performance testing for a journey orchestration hub (spike HUB-002)`_

## Responsibility

Provides an integration test suite for the HUB-002 spike's MCP (Model Context Protocol) server, exercising journey workflow operations (compile, run, status) via a `fastmcp` client. Tests cover end-to-end journey execution, server connectivity checks, session management (persistence, concurrency, isolation, multiple runs), error handling, and latency benchmarking that compares MCP tool-call overhead against equivalent REST API calls using `httpx`. The module is isolated with no internal fan-in/fan-out, functioning as a standalone verification harness for the spike.

## Public surface

- `test_journey_workflow`
- `test_latency_measurements`
- `test_session_management`
- `test_error_journey`
- `test_server_connection`
- `test_multiple_runs_in_session`
- `test_session_persistence`
- `test_concurrent_sessions`
- `test_session_isolation`
- `compare_compile_latency`
- `compare_run_latency`
- `compare_status_latency`
- `load_journey_manifest`
- `call_mcp_tool`
- `extract_id_from_response`
- `measure_latency`
- `main`

## Collaborators

- `fastmcp`
- `httpx`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/tests/test_client.py` | This file contains integration tests for an MCP (Model Context Protocol) client that tests journe… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |
| `spikes/HUB-002/tests/test_mcp_vs_rest_latency.py` | This file implements latency benchmarking tests that compare MCP (Model Context Protocol) tool ca… | `load_journey_manifest`, `extract_id_from_response`, `calculate_expected_execution_time`, … (+9) |
| `spikes/HUB-002/tests/test_server_connection.py` | This file provides a test suite for verifying MCP server connectivity and responsiveness. It cont… | `test_server_connection`, `main` |
| `spikes/HUB-002/tests/test_session_management.py` | This test file validates session management functionality by testing multiple runs within session… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |

---

See also: [Modules index](index.md) — every module in this run.

# Module — `spikes/HUB-002/tests`

_Domain hint: `MCP server integration/performance testing for journey orchestration`_

## Responsibility

Provides an integration test suite for the HUB-002 spike's MCP (Model Context Protocol) server, validating journey workflow operations (compile, run, status), server connectivity, session management (persistence, concurrency, isolation), error handling, and performance benchmarking that compares MCP tool-call latency against equivalent REST API calls. Each test module is runnable standalone via a `main` entry point. The module is isolated in the dependency graph, indicating it exercises the MCP server externally through the `fastmcp` client rather than importing local project code.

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
| `spikes/HUB-002/tests/test_client.py` | This test file validates the MCP client functionality for journey workflows, including compiling,… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |
| `spikes/HUB-002/tests/test_mcp_vs_rest_latency.py` | This file is responsible for performance testing and comparing latency between MCP (Model Context… | `load_journey_manifest`, `extract_id_from_response`, `calculate_expected_execution_time`, … (+9) |
| `spikes/HUB-002/tests/test_server_connection.py` | This test file verifies that the MCP server can be connected to, is responding correctly, and has… | `test_server_connection`, `main` |
| `spikes/HUB-002/tests/test_session_management.py` | This file contains integration tests for session management functionality in an MCP server, testi… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |

---

See also: [Modules index](index.md) — every module in this run.

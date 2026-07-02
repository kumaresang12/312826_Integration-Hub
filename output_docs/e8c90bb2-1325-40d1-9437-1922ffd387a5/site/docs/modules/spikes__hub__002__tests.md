# Module — `spikes/HUB-002/tests`

_Domain hint: `MCP (Model Context Protocol) server integration testing for journey orchestration`_

## Responsibility

Provides an isolated integration test suite for the HUB-002 spike's FastMCP server, exercising journey workflows (compile/run/status), session management (persistence, concurrency, isolation), server connectivity health checks, and comparative latency benchmarking between MCP and REST API implementations. Tests connect to a running MCP server via the fastmcp client, load journey manifests from disk, and report timing statistics including percentiles and overhead calculations.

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
- `call_mcp_tool`
- `load_journey_manifest`
- `measure_latency`
- `main`

## Collaborators

- `fastmcp`
- `httpx`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/tests/test_client.py` | This test file validates the MCP client integration by testing journey workflows, latency measure… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |
| `spikes/HUB-002/tests/test_mcp_vs_rest_latency.py` | This test file compares latency performance between MCP (Model Context Protocol) and REST API imp… | `load_journey_manifest`, `extract_id_from_response`, `calculate_expected_execution_time`, … (+9) |
| `spikes/HUB-002/tests/test_server_connection.py` | Test file that verifies connectivity and functionality of an MCP (Model Context Protocol) server… | `test_server_connection`, `main` |
| `spikes/HUB-002/tests/test_session_management.py` | This file contains integration tests for session management functionality in an MCP (Model Contex… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |

---

See also: [Modules index](index.md) — every module in this run.

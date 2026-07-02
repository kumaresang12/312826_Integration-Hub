# Module — `spikes/HUB-002/tests`

_Domain hint: `MCP server testing / journey workflow orchestration spike (HUB-002)`_

## Responsibility

Provides an isolated integration and benchmarking test suite for the HUB-002 spike's MCP (Model Context Protocol) server. Tests exercise journey compilation, execution, and status-polling tools over a FastMCP client, verifying end-to-end workflow correctness, session persistence/isolation/concurrency, server connectivity and tool discovery, error handling, and comparative latency between the MCP interface and an equivalent REST API. The module is self-contained (no in-repo fan-in/fan-out) and serves as a standalone validation harness for the spike.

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
- `measure_mcp_latency`
- `measure_rest_latency`
- `measure_rest_run_latency`
- `call_rest_api`
- `calculate_expected_execution_time`
- `create_run_in_session`
- `main`

## Collaborators

- `fastmcp`
- `fastmcp.exceptions`
- `httpx`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/tests/test_client.py` | This file provides a comprehensive test suite for an MCP (Model Context Protocol) client, testing… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |
| `spikes/HUB-002/tests/test_mcp_vs_rest_latency.py` | This file conducts performance benchmarking tests comparing latency between MCP (Model Context Pr… | `load_journey_manifest`, `extract_id_from_response`, `calculate_expected_execution_time`, … (+9) |
| `spikes/HUB-002/tests/test_server_connection.py` | This test file verifies that the MCP server is accessible and contains expected tools. It provide… | `test_server_connection`, `main` |
| `spikes/HUB-002/tests/test_session_management.py` | This test file verifies session management functionality in an MCP (Model Context Protocol) serve… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |

---

See also: [Modules index](index.md) — every module in this run.

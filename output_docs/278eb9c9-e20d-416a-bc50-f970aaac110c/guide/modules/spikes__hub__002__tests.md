# Module — `spikes/HUB-002/tests`

_Domain hint: `MCP (Model Context Protocol) journey orchestration — testing/validation for a spike comparing MCP vs REST protocols`_

## Responsibility

Integration and performance test suite for the HUB-002 spike's FastMCP journey server. Exercises the full journey workflow (compile → run → status), session management (multiple runs, persistence, concurrency, isolation), server connectivity, error handling, and benchmarks MCP protocol latency against an equivalent REST API. This module is isolated in the dependency graph — it stands alone as a test/validation harness for the spike, not consumed by other modules.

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
- `fastmcp.exceptions`
- `httpx`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/tests/test_client.py` | This file provides comprehensive integration tests for MCP (Model Context Protocol) journey workf… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |
| `spikes/HUB-002/tests/test_mcp_vs_rest_latency.py` | This file is a performance testing suite that compares latency between MCP (Model Context Protoco… | `load_journey_manifest`, `extract_id_from_response`, `calculate_expected_execution_time`, … (+9) |
| `spikes/HUB-002/tests/test_server_connection.py` | This file provides a test suite for verifying connectivity and basic functionality of an MCP (Mod… | `test_server_connection`, `main` |
| `spikes/HUB-002/tests/test_session_management.py` | This test file validates session management functionality for MCP (Model Context Protocol) journe… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |

---

See also: [Modules index](index.md) — every module in this run.

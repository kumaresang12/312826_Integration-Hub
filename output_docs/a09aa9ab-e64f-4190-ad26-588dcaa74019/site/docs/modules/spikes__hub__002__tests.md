# Module — `spikes/HUB-002/tests`

_Domain hint: `MCP journey workflow orchestration — spike/prototype testing`_

## Responsibility

Provides an isolated integration and benchmarking test suite for the HUB-002 spike's MCP (Model Context Protocol) server implementation of journey workflows. Covers end-to-end journey compile/run/status flows, tool latency measurements, session lifecycle (persistence, concurrency, isolation), error handling, basic server connectivity checks, and a comparative latency benchmark between MCP and REST APIs with statistical analysis (min/max/avg/median/stdev/p95/p99).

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

## Collaborators

- `fastmcp`
- `httpx`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/tests/test_client.py` | This test file validates the MCP (Model Context Protocol) client functionality for journey workfl… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |
| `spikes/HUB-002/tests/test_mcp_vs_rest_latency.py` | This file is responsible for benchmarking and comparing latency between MCP (Model Context Protoc… | `load_journey_manifest`, `extract_id_from_response`, `calculate_expected_execution_time`, … (+9) |
| `spikes/HUB-002/tests/test_server_connection.py` | This test file verifies the MCP server's connectivity and availability by checking if it responds… | `test_server_connection`, `main` |
| `spikes/HUB-002/tests/test_session_management.py` | This file contains integration tests for session management functionality in an MCP (Model Contex… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |

---

See also: [Modules index](index.md) — every module in this run.

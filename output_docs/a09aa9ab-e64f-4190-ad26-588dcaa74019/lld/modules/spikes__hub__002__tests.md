# Module — `spikes/HUB-002/tests` (LLD)

The `spikes/HUB-002/tests` module provides an isolated integration and benchmarking test suite for the HUB-002 spike's MCP server implementation of journey workflows, verifying end-to-end compile/run/status flows, session lifecycle (persistence, concurrency, isolation), and comparative latency analysis against REST endpoints. With zero fan-in and zero fan-out, this module is a pure leaf: it exercises the MCP server through external dependencies `fastmcp` and `httpx` but contributes no reusable abstractions to the rest of the system. The sixteen exported symbols—`test_journey_workflow`, `test_session_persistence`, `compare_compile_latency`, and others—form a comprehensive public surface that doubles as executable documentation for the spike's protocol behavior and performance envelope.

The test suite spans four files (`test_client.py`, `test_mcp_vs_rest_latency.py`, `test_server_connection.py`, `test_session_management.py`), each targeting a distinct dimension of the MCP server's contract. `test_mcp_vs_rest_latency.py` exposes functions like `compare_compile_latency` and `compare_run_latency` that compute statistical distributions (min/max/avg/median/stdev/p95/p99) to quantify protocol overhead. The absence of internal collaborators signals that this module owns its test fixtures outright rather than importing shared harnesses—appropriate for a spike whose insights may not generalize.

For the complete file manifest and individual test purposes, refer to the **Codebase Guide** entry for `spikes/HUB-002/tests`.

_Domain hint: `MCP journey workflow orchestration — spike/prototype testing`_

## Responsibility

Provides an isolated integration and benchmarking test suite for the HUB-002 spike's MCP (Model Context Protocol) server implementation of journey workflows. Covers end-to-end journey compile/run/status flows, tool latency measurements, session lifecycle (persistence, concurrency, isolation), error handling, basic server connectivity checks, and a comparative latency benchmark between MCP and REST APIs with statistical analysis (min/max/avg/median/stdev/p95/p99).

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 16 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/tests/test_client.py` | This test file validates the MCP (Model Context Protocol) client functionality for journey workfl… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |
| `spikes/HUB-002/tests/test_mcp_vs_rest_latency.py` | This file is responsible for benchmarking and comparing latency between MCP (Model Context Protoc… | `load_journey_manifest`, `extract_id_from_response`, `calculate_expected_execution_time`, … (+9) |
| `spikes/HUB-002/tests/test_server_connection.py` | This test file verifies the MCP server's connectivity and availability by checking if it responds… | `test_server_connection`, `main` |
| `spikes/HUB-002/tests/test_session_management.py` | This file contains integration tests for session management functionality in an MCP (Model Contex… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

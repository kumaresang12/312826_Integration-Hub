# Module — `spikes/HUB-002/tests` (LLD)

The `spikes/HUB-002/tests` module carries the full integration test burden for the HUB-002 spike's FastMCP server implementation, validating journey orchestration workflows and session lifecycle semantics against a live MCP endpoint. With zero fan-in and zero fan-out, it operates as a leaf module isolated from the production codebase, depending solely on external collaborators `fastmcp` and `httpx` to drive protocol interactions. The public surface exposes twelve discrete test functions spanning connection health (`test_server_connection`), multi-step journey execution (`test_journey_workflow`, `test_error_journey`), session boundaries (`test_session_persistence`, `test_concurrent_sessions`, `test_session_isolation`), and comparative latency benchmarking (`compare_compile_latency`, `compare_run_latency`, `compare_status_latency`) between MCP and REST transports.

The module's four test files—`test_client.py`, `test_mcp_vs_rest_latency.py`, `test_server_connection.py`, and `test_session_management.py`—load journey manifests from disk and issue compile/run/status commands over the MCP protocol, collecting timing percentiles and overhead metrics. Because no other modules depend on this test suite, it remains free to evolve independently of the spike's server logic, though its hardcoded dependency on a running server introduces external state coupling. The absence of dependent modules confirms its role as a verification boundary rather than a reusable test harness.

For file-level detail and individual test case mappings, consult the Codebase Guide entry for `spikes/HUB-002/tests`.

_Domain hint: `MCP (Model Context Protocol) server integration testing for journey orchestration`_

## Responsibility

Provides an isolated integration test suite for the HUB-002 spike's FastMCP server, exercising journey workflows (compile/run/status), session management (persistence, concurrency, isolation), server connectivity health checks, and comparative latency benchmarking between MCP and REST API implementations. Tests connect to a running MCP server via the fastmcp client, load journey manifests from disk, and report timing statistics including percentiles and overhead calculations.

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
- `call_mcp_tool`
- `load_journey_manifest`
- `measure_latency`
- `main`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/tests/test_client.py` | This test file validates the MCP client integration by testing journey workflows, latency measure… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |
| `spikes/HUB-002/tests/test_mcp_vs_rest_latency.py` | This test file compares latency performance between MCP (Model Context Protocol) and REST API imp… | `load_journey_manifest`, `extract_id_from_response`, `calculate_expected_execution_time`, … (+9) |
| `spikes/HUB-002/tests/test_server_connection.py` | Test file that verifies connectivity and functionality of an MCP (Model Context Protocol) server… | `test_server_connection`, `main` |
| `spikes/HUB-002/tests/test_session_management.py` | This file contains integration tests for session management functionality in an MCP (Model Contex… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

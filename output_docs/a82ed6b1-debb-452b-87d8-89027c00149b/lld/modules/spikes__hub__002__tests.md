# Module — `spikes/HUB-002/tests` (LLD)

The `spikes/HUB-002/tests` module carries responsibility for integration and performance verification of the HUB-002 spike's MCP server, which orchestrates journey workflows through compile, run, and status operations. With a public surface of 17 test functions spread across four files—including `test_client.py`, `test_mcp_vs_rest_latency.py`, `test_server_connection.py`, and `test_session_management.py`—the suite exercises end-to-end scenarios using a `fastmcp` client while also benchmarking MCP tool-call overhead against equivalent `httpx` REST API calls. The latency comparison functions `compare_compile_latency`, `compare_run_latency`, and `compare_status_latency` quantify protocol performance trade-offs, a critical input for deciding whether to adopt MCP in production.

This module exhibits zero fan-in and zero fan-out, making it a true leaf module with no internal collaborators—its sole dependencies are the external libraries `fastmcp` and `httpx`. The isolation is intentional: as a spike verification harness, it validates the MCP server's behavior without coupling to other system components. Tests cover session persistence (`test_session_persistence`), concurrent session handling (`test_concurrent_sessions`), session isolation guarantees (`test_session_isolation`), and error journey scenarios (`test_error_journey`), ensuring the server maintains correct state boundaries under load.

For a file-level breakdown of the test suite and individual test purposes, consult the **Codebase Guide** entry for `spikes/HUB-002/tests`, which enumerates all test modules and their scopes within the spike's validation strategy.

_Domain hint: `MCP server integration/performance testing for a journey orchestration hub (spike HUB-002)`_

## Responsibility

Provides an integration test suite for the HUB-002 spike's MCP (Model Context Protocol) server, exercising journey workflow operations (compile, run, status) via a `fastmcp` client. Tests cover end-to-end journey execution, server connectivity checks, session management (persistence, concurrency, isolation, multiple runs), error handling, and latency benchmarking that compares MCP tool-call overhead against equivalent REST API calls using `httpx`. The module is isolated with no internal fan-in/fan-out, functioning as a standalone verification harness for the spike.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 17 symbol(s) |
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
- `main`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/tests/test_client.py` | This file contains integration tests for an MCP (Model Context Protocol) client that tests journe… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |
| `spikes/HUB-002/tests/test_mcp_vs_rest_latency.py` | This file implements latency benchmarking tests that compare MCP (Model Context Protocol) tool ca… | `load_journey_manifest`, `extract_id_from_response`, `calculate_expected_execution_time`, … (+9) |
| `spikes/HUB-002/tests/test_server_connection.py` | This file provides a test suite for verifying MCP server connectivity and responsiveness. It cont… | `test_server_connection`, `main` |
| `spikes/HUB-002/tests/test_session_management.py` | This test file validates session management functionality by testing multiple runs within session… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

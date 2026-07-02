# Module — `spikes/HUB-002/tests` (LLD)

The `spikes/HUB-002/tests` module carries the responsibility of validating the HUB-002 spike's MCP server through isolated integration and benchmarking tests. It exercises journey compilation, execution, and status-polling tools over a `fastmcp` client, verifying end-to-end workflow correctness, session persistence, isolation, concurrency, and error handling. Because this module has zero fan-in and zero fan-out within the repository, it functions as a leaf test harness—no other module depends on it, and it depends only on external libraries (`fastmcp`, `fastmcp.exceptions`, `httpx`). This isolation ensures the test suite remains a pure validation layer without coupling to production code paths.

The public surface exports twelve test functions (including `test_journey_workflow`, `test_session_management`, `test_error_journey`, `test_server_connection`) and three latency comparison functions (`compare_compile_latency`, `compare_run_latency`, `compare_status_latency`) that benchmark MCP tool invocations against an equivalent REST API. The absence of internal collaborators confirms that all test fixtures and assertions live entirely within the module's four files, with `test_client.py` providing the comprehensive suite, `test_mcp_vs_rest_latency.py` conducting performance comparisons, and `test_server_connection.py` and `test_session_management.py` isolating connectivity and state-management concerns. This design allows engineers to execute the entire test battery without navigating dependency graphs or mocking in-repo modules.

For a file-by-file breakdown of the test cases and their fixtures, see the Codebase Guide entry for `spikes/HUB-002/tests`, which enumerates all four test modules and their individual purposes.

_Domain hint: `MCP server testing / journey workflow orchestration spike (HUB-002)`_

## Responsibility

Provides an isolated integration and benchmarking test suite for the HUB-002 spike's MCP (Model Context Protocol) server. Tests exercise journey compilation, execution, and status-polling tools over a FastMCP client, verifying end-to-end workflow correctness, session persistence/isolation/concurrency, server connectivity and tool discovery, error handling, and comparative latency between the MCP interface and an equivalent REST API. The module is self-contained (no in-repo fan-in/fan-out) and serves as a standalone validation harness for the spike.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 23 symbol(s) |
| Collaborators | 3 |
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
- `measure_mcp_latency`
- `measure_rest_latency`
- `measure_rest_run_latency`
- `call_rest_api`
- `calculate_expected_execution_time`
- `create_run_in_session`
- `main`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/tests/test_client.py` | This file provides a comprehensive test suite for an MCP (Model Context Protocol) client, testing… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |
| `spikes/HUB-002/tests/test_mcp_vs_rest_latency.py` | This file conducts performance benchmarking tests comparing latency between MCP (Model Context Pr… | `load_journey_manifest`, `extract_id_from_response`, `calculate_expected_execution_time`, … (+9) |
| `spikes/HUB-002/tests/test_server_connection.py` | This test file verifies that the MCP server is accessible and contains expected tools. It provide… | `test_server_connection`, `main` |
| `spikes/HUB-002/tests/test_session_management.py` | This test file verifies session management functionality in an MCP (Model Context Protocol) serve… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

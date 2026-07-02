# Module — `spikes/HUB-002/tests` (LLD)

The `spikes/HUB-002/tests` module serves as a validation harness for the HUB-002 spike, which compares MCP (Model Context Protocol) against REST for journey orchestration. With zero fan-in and zero fan-out, this is a pure leaf module—it depends on `fastmcp`, `fastmcp.exceptions`, and `httpx` for client mechanics, but no other module in the system consumes it. Its public surface exports twelve test functions spanning integration (`test_journey_workflow`, `test_error_journey`), session semantics (`test_session_persistence`, `test_concurrent_sessions`, `test_session_isolation`), and latency benchmarks (`compare_compile_latency`, `compare_run_latency`, `compare_status_latency`). The surface also includes `test_server_connection` and `test_multiple_runs_in_session`, which exercise connectivity and stateful interaction patterns.

Because the module is dependency-isolated, it can be run independently of the rest of the codebase—ideal for spike validation. The test suite covers the full journey lifecycle (compile → run → status), multi-run session continuity, and concurrent session isolation, ensuring both functional correctness and performance characteristics are observable. The latency comparison functions directly measure MCP protocol overhead against a REST baseline, providing quantitative evidence for the spike's architectural decision.

For the complete file listing—including `test_client.py`, `test_mcp_vs_rest_latency.py`, `test_server_connection.py`, and `test_session_management.py`—consult the **Codebase Guide** entry for this module, which enumerates all four test files and their individual responsibilities.

_Domain hint: `MCP (Model Context Protocol) journey orchestration — testing/validation for a spike comparing MCP vs REST protocols`_

## Responsibility

Integration and performance test suite for the HUB-002 spike's FastMCP journey server. Exercises the full journey workflow (compile → run → status), session management (multiple runs, persistence, concurrency, isolation), server connectivity, error handling, and benchmarks MCP protocol latency against an equivalent REST API. This module is isolated in the dependency graph — it stands alone as a test/validation harness for the spike, not consumed by other modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 17 symbol(s) |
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
- `main`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/tests/test_client.py` | This file provides comprehensive integration tests for MCP (Model Context Protocol) journey workf… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |
| `spikes/HUB-002/tests/test_mcp_vs_rest_latency.py` | This file is a performance testing suite that compares latency between MCP (Model Context Protoco… | `load_journey_manifest`, `extract_id_from_response`, `calculate_expected_execution_time`, … (+9) |
| `spikes/HUB-002/tests/test_server_connection.py` | This file provides a test suite for verifying connectivity and basic functionality of an MCP (Mod… | `test_server_connection`, `main` |
| `spikes/HUB-002/tests/test_session_management.py` | This test file validates session management functionality for MCP (Model Context Protocol) journe… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+6) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

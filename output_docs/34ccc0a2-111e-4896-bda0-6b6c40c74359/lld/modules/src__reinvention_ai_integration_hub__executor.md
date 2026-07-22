# Module — `src/reinvention_ai_integration_hub/executor` (LLD)

The `src/reinvocation_ai_integration_hub/executor` module carries responsibility for mapping abstract workflow steps onto concrete MCP tools at execution time, exposing both a hardcoded `MCPToolMatcher` for scripted demo flows and a `DynamicMCPToolMatcher` that performs LLM-driven semantic matching against tools discovered at runtime. Its two collaborators—`core.mcp_connector` for tool discovery and `models.chat_completion` for the LLM reasoning layer—are accessed through lazy imports guarded by `__getattr__` in the package init, deferring heavyweight dependencies until a matcher is actually instantiated.

Despite appearing in the static module graph, this package shows zero fan-in and zero fan-out, which signals that consumers wire the matchers at runtime (probably via configuration or reflection) rather than through direct import statements. This design keeps the executor decoupled from the surrounding workflow engine but makes the call chain invisible to static analysis; onboarding engineers will need to trace runtime instantiation points to understand where `MCPToolMatcher` and `DynamicMCPToolMatcher` plug into the execution pipeline. The absence of degraded files and the narrow two-symbol public surface suggest a stable, well-scoped interface, though the isolation also means no other module enforces its continued relevance through static dependency pressure.

For the two files that implement lazy loading and the matching strategies themselves, consult the **Codebase Guide** entry for `src/reinvocation_ai_integration_hub/executor`, which enumerates `__init__.py` and `mcp_tool_matcher.py` in detail.

_Domain hint: `AI workflow orchestration / MCP (Model Context Protocol) tool integration`_

## Responsibility

Provides tool-matching logic that maps abstract workflow steps to concrete MCP tools during workflow execution. Exposes a hardcoded `MCPToolMatcher` for scripted market-research demo flows and a `DynamicMCPToolMatcher` that leverages LLM-based semantic matching to resolve steps against tools discovered at runtime. The package `__init__` uses lazy loading via module-level attribute access to defer imports until the matchers are actually used. Currently isolated in the module dependency graph (no fan-in/fan-out), suggesting it is either standalone or wired in at runtime rather than through static imports.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 2 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `MCPToolMatcher`
- `DynamicMCPToolMatcher`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/executor/__init__.py` | Provides lazy-loading module initialization for the executor package, dynamically importing MCPTo… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |
| `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py` | This file provides tool matching logic for workflow execution, supporting both hardcoded market-r… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__executor.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

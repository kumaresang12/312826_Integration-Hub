# Module — `src/reinvention_ai_integration_hub/executor`

_Domain hint: `AI workflow orchestration / MCP (Model Context Protocol) tool integration`_

## Responsibility

Provides tool-matching logic that maps abstract workflow steps to concrete MCP tools during workflow execution. Exposes a hardcoded `MCPToolMatcher` for scripted market-research demo flows and a `DynamicMCPToolMatcher` that leverages LLM-based semantic matching to resolve steps against tools discovered at runtime. The package `__init__` uses lazy loading via module-level attribute access to defer imports until the matchers are actually used. Currently isolated in the module dependency graph (no fan-in/fan-out), suggesting it is either standalone or wired in at runtime rather than through static imports.

## Public surface

- `MCPToolMatcher`
- `DynamicMCPToolMatcher`

## Collaborators

- `core.mcp_connector`
- `models.chat_completion`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/executor/__init__.py` | Provides lazy-loading module initialization for the executor package, dynamically importing MCPTo… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |
| `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py` | This file provides tool matching logic for workflow execution, supporting both hardcoded market-r… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |

---

See also: [Modules index](index.md) — every module in this run.

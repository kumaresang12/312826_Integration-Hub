# Module — `src/reinvention_ai_integration_hub/executor`

_Domain hint: `AI workflow execution / MCP tool orchestration`_

## Responsibility

Provides tool-matching strategies that map workflow plan steps to appropriate MCP tools for execution. Exposes both a lightweight keyword/regex-based matcher tailored to market-research workflows and a dynamic LLM-driven matcher that semantically selects tools from a dynamically discovered catalog, with lexical fallback. The package uses lazy imports in its `__init__` to defer loading until the matchers are accessed. This module appears isolated in the current dependency graph (no recorded fan-in/fan-out), but internally it relies on `core.mcp_connector` for tool discovery and `models.chat_completion` for LLM-based matching.

## Public surface

- `MCPToolMatcher`
- `DynamicMCPToolMatcher`

## Collaborators

- `core.mcp_connector`
- `models.chat_completion`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/executor/__init__.py` | This file serves as the executor package initializer, providing lazy-loading functionality for to… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |
| `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py` | Provides tool-matching strategies for routing workflow steps to appropriate MCP tools. Includes a… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |

---

See also: [Modules index](index.md) — every module in this run.

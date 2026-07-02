# Module — `src/reinvention_ai_integration_hub/executor`

_Domain hint: `AI workflow orchestration / MCP tool routing for integration hub`_

## Responsibility

Provides tool-matching logic that maps workflow steps to appropriate MCP (Model Context Protocol) tools. Exposes a domain-specific `MCPToolMatcher` for market-research workflows and a generic `DynamicMCPToolMatcher` that performs LLM-based semantic matching with lexical fallback to dynamically route arbitrary workflow steps to available MCP tools. The module uses lazy loading via `__init__.py` to defer imports until needed. It appears isolated in the dependency graph, suggesting it is either a leaf utility or accessed via dynamic/runtime resolution rather than static imports.

## Public surface

- `MCPToolMatcher`
- `DynamicMCPToolMatcher`

## Collaborators

- `core.mcp_connector`
- `models.chat_completion`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/executor/__init__.py` | This file serves as the package initializer for the executor module, implementing lazy loading of… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |
| `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py` | This file provides tool matchers that map workflow steps to appropriate MCP (Model Context Protoc… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |

---

See also: [Modules index](index.md) — every module in this run.

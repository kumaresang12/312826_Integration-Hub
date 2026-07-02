# Module — `src/reinvention_ai_integration_hub/executor`

_Domain hint: `AI workflow orchestration / MCP tool routing for market research`_

## Responsibility

Provides the executor layer responsible for mapping abstract workflow steps to concrete MCP (Model Context Protocol) tool invocations. It exposes two matching strategies: `MCPToolMatcher`, a lightweight heuristic matcher tailored for market-research workflows, and `DynamicMCPToolMatcher`, an LLM-driven semantic matcher that resolves steps against tools discovered at runtime. The package uses lazy `__getattr__` loading to defer heavy imports until accessed. The module is currently isolated in the dependency graph (no fan-in or fan-out), suggesting it is a standalone component intended to be wired in by higher-level orchestration code.

## Public surface

- `MCPToolMatcher`
- `DynamicMCPToolMatcher`

## Collaborators

- `core.mcp_connector`
- `models.chat_completion`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/executor/__init__.py` | This file serves as the package entry point for the executor module, providing lazy loading of MC… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |
| `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py` | Provides tool matching strategies for mapping workflow steps to MCP tools, including a lightweigh… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |

---

See also: [Modules index](index.md) — every module in this run.

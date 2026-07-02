# Module — `src/reinvention_ai_integration_hub/executor` (LLD)

The `src/reinvention_ai_integration_hub/executor` module serves as the executor layer responsible for mapping abstract workflow steps to concrete MCP (Model Context Protocol) tool invocations. It exposes two matching strategies—`MCPToolMatcher`, a lightweight heuristic matcher tailored for market-research workflows, and `DynamicMCPToolMatcher`, an LLM-driven semantic matcher that resolves steps against tools discovered at runtime—allowing orchestration code to choose between speed and semantic depth. The module defers heavy imports via lazy `__getattr__` loading, a design choice that keeps startup costs low until a specific matcher is actually accessed.

The executor collaborates with `core.mcp_connector` to discover and invoke tools and with `models.chat_completion` to drive the semantic matching logic in `DynamicMCPToolMatcher`. Despite these collaborations, the module registers zero fan-in and zero fan-out, meaning no other module currently depends on it and it does not depend on any other application modules—only on cross-cutting concerns. This isolation indicates the executor is a standalone component waiting to be wired into higher-level orchestration code, likely at a composition root outside the measured graph.

For the full file manifest and per-file purpose statements inside this module, consult the Codebase Guide entry for `src/reinvention_ai_integration_hub/executor`.

_Domain hint: `AI workflow orchestration / MCP tool routing for market research`_

## Responsibility

Provides the executor layer responsible for mapping abstract workflow steps to concrete MCP (Model Context Protocol) tool invocations. It exposes two matching strategies: `MCPToolMatcher`, a lightweight heuristic matcher tailored for market-research workflows, and `DynamicMCPToolMatcher`, an LLM-driven semantic matcher that resolves steps against tools discovered at runtime. The package uses lazy `__getattr__` loading to defer heavy imports until accessed. The module is currently isolated in the dependency graph (no fan-in or fan-out), suggesting it is a standalone component intended to be wired in by higher-level orchestration code.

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
| `src/reinvention_ai_integration_hub/executor/__init__.py` | This file serves as the package entry point for the executor module, providing lazy loading of MC… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |
| `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py` | Provides tool matching strategies for mapping workflow steps to MCP tools, including a lightweigh… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__executor.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

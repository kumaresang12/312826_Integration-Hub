# Module — `src/reinvention_ai_integration_hub/executor` (LLD)

The `src/reinvention_ai_integration_hub/executor` module supplies tool-matching strategies that bridge workflow plan steps and concrete MCP (Model Context Protocol) tools, exposing `MCPToolMatcher` and `DynamicMCPToolMatcher` as its public surface. Both matchers delegate tool discovery to `core.mcp_connector` and rely on `models.chat_completion` for LLM-driven semantic matching when the dynamic path is taken; the static matcher hard-codes market-research patterns while the dynamic variant falls back to lexical similarity if the LLM call fails. With zero fan-in and zero fan-out at the module level—no dependent or dependency modules recorded—this component sits in isolation from the rest of the codebase's module graph, suggesting it is either invoked through non-module boundaries (direct script imports, runtime plugin loading) or the dependency analysis has not yet captured its downstream consumers.

The module's lazy-loading `__init__.py` defers instantiation of the matchers until explicitly requested, keeping import-time overhead minimal and allowing the caller to select the appropriate strategy at runtime. A reader seeking the concrete file structure—how `mcp_tool_matcher.py` implements both variants, how the package init orchestrates lazy imports—should consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/executor`, which enumerates the two files and their individual purposes.

_Domain hint: `AI workflow orchestration / MCP tool selection for executing plan steps (market research automation)`_

## Responsibility

Provides tool-matching strategies for mapping workflow plan steps to concrete MCP (Model Context Protocol) tools within the executor pipeline. Offers both a static/hard-coded matcher tailored to market-research patterns and a dynamic LLM-driven semantic matcher with lexical fallbacks. Exposes these via lazy-loaded imports so consumers can retrieve them on demand.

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
| `src/reinvention_ai_integration_hub/executor/__init__.py` | Provides lazy-loading module initialization for the executor package, specifically enabling on-de… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |
| `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py` | Provides tool-matching strategies that map workflow plan steps to specific MCP tools, either thro… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__executor.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

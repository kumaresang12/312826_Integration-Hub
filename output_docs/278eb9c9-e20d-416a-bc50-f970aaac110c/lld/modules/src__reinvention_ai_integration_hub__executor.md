# Module — `src/reinvention_ai_integration_hub/executor` (LLD)

The `src/reinvention_ai_integration_hub/executor` module supplies tool-matching strategies that bridge workflow plan steps to executable MCP tools, exporting `MCPToolMatcher` for lightweight keyword/regex routing in market-research workflows and `DynamicMCPToolMatcher` for LLM-driven semantic selection with lexical fallback. Internally it collaborates with `core.mcp_connector` for dynamic tool catalog discovery and `models.chat_completion` to power the semantic matcher, yet the substrate records zero fan-in and zero fan-out—indicating either this module has not yet been wired into the broader system or the dependency scanner missed the call-sites. The package `__init__.py` implements lazy imports to defer loading until a matcher is accessed, reducing startup overhead.

The public surface remains deliberately narrow: two matcher classes that encapsulate distinct selection strategies without exposing the underlying MCP client or LLM invocation details. This isolation is architectural—callers receive a matcher interface and need not manage tool catalogs or prompt engineering—but the absence of recorded dependents suggests the executor may be under active development or awaiting integration with a higher-level orchestrator. Readers seeking integration points should verify whether upstream workflow engines or plan interpreters already import these matchers, as the current graph may not reflect runtime composition.

For a complete file listing and per-file purpose statements within this module, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/executor`.

_Domain hint: `AI workflow execution / MCP tool orchestration`_

## Responsibility

Provides tool-matching strategies that map workflow plan steps to appropriate MCP tools for execution. Exposes both a lightweight keyword/regex-based matcher tailored to market-research workflows and a dynamic LLM-driven matcher that semantically selects tools from a dynamically discovered catalog, with lexical fallback. The package uses lazy imports in its `__init__` to defer loading until the matchers are accessed. This module appears isolated in the current dependency graph (no recorded fan-in/fan-out), but internally it relies on `core.mcp_connector` for tool discovery and `models.chat_completion` for LLM-based matching.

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
| `src/reinvention_ai_integration_hub/executor/__init__.py` | This file serves as the executor package initializer, providing lazy-loading functionality for to… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |
| `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py` | Provides tool-matching strategies for routing workflow steps to appropriate MCP tools. Includes a… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__executor.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

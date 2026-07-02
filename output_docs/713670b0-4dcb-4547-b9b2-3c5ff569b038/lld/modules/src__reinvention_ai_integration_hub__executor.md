# Module — `src/reinvention_ai_integration_hub/executor` (LLD)

The `src/reinvocation_ai_integration_hub/executor` module houses tool-matching logic that bridges workflow steps to Model Context Protocol tools, exporting `MCPToolMatcher` for domain-specific market-research routing and `DynamicMCPToolMatcher` for LLM-powered semantic selection with lexical fallback. Both classes collaborate with `core.mcp_connector` to access available tools and `models.chat_completion` to perform the semantic matching itself. Despite its central role in orchestrating MCP tool invocation, the module exhibits zero fan-in and zero fan-out—no other modules statically import from it—suggesting runtime discovery or reflection-based access patterns that obscure its true dependents in the static graph.

The public surface is deliberately narrow: two matchers that encapsulate the routing strategy, with lazy loading via `__init__.py` deferring imports until the symbols are actually requested. This isolation presents a navigability challenge: engineers debugging a workflow execution won't find explicit import statements leading them here, requiring knowledge of the runtime resolution mechanism or grep-based discovery. The lack of reverse dependencies also means changes to the matcher contracts won't trigger compile-time failures elsewhere, raising the coupling risk if consuming code relies on undocumented behavior.

For file-level implementation details, including the semantic-matching algorithm and lexical fallback heuristics within `mcp_tool_matcher.py`, consult the **Codebase Guide** entry for this module.

_Domain hint: `AI workflow orchestration / MCP tool routing for integration hub`_

## Responsibility

Provides tool-matching logic that maps workflow steps to appropriate MCP (Model Context Protocol) tools. Exposes a domain-specific `MCPToolMatcher` for market-research workflows and a generic `DynamicMCPToolMatcher` that performs LLM-based semantic matching with lexical fallback to dynamically route arbitrary workflow steps to available MCP tools. The module uses lazy loading via `__init__.py` to defer imports until needed. It appears isolated in the dependency graph, suggesting it is either a leaf utility or accessed via dynamic/runtime resolution rather than static imports.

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
| `src/reinvention_ai_integration_hub/executor/__init__.py` | This file serves as the package initializer for the executor module, implementing lazy loading of… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |
| `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py` | This file provides tool matchers that map workflow steps to appropriate MCP (Model Context Protoc… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__executor.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

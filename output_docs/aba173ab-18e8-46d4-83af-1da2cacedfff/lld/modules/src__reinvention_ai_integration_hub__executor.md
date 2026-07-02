# Module — `src/reinvention_ai_integration_hub/executor` (LLD)

The `src/reinvention_ai_integration_hub/executor` module implements the execution-planning layer that translates high-level LLM workflow plans into invocable MCP tool calls. It exposes `MCPToolMatcher` (a hardcoded demo-oriented matcher for market-research scenarios) and `DynamicMCPToolMatcher` (an LLM-driven matcher for general workflows), both drawing on `core.mcp_connector` to resolve tool availability and `models.chat_completion` for dynamic reasoning. The dual-strategy design reflects a pragmatic trade-off: deterministic matching for known use cases versus flexible LLM-mediated matching when the plan shape is unpredictable.

The module currently exhibits zero fan-in and zero fan-out within the internal module graph, meaning no other tracked module imports it and it does not depend on sibling modules—only on external collaborators. This isolation suggests either that consuming code lives outside the analyzed module hierarchy (for instance, in a top-level script or a yet-to-be-modularized orchestrator) or that the executor is awaiting integration into a broader workflow engine. Without internal dependents, readers cannot trace how these matchers feed into downstream execution logic from the dependency graph alone.

For a complete file listing and implementation notes—including lazy import patterns in `__init__.py` and the dual-matcher logic in `mcp_tool_matcher.py`—consult the Codebase Guide entry for this module.

_Domain hint: `AI workflow orchestration / MCP tool execution`_

## Responsibility

Provides tool-matching logic that maps multi-step LLM-generated workflow plans to concrete MCP (Model Context Protocol) tool invocations. Exposes both a hardcoded matcher tailored for market-research demo scenarios and a dynamic LLM-driven matcher for general workflows, serving as the execution-planning layer that bridges high-level plans and callable MCP tools. The module is currently isolated in the dependency graph with no known internal consumers or dependents.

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
| `src/reinvention_ai_integration_hub/executor/__init__.py` | This file serves as the package entry point for the executor module, providing lazy imports of MC… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |
| `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py` | This file provides tool-matching logic for mapping multi-step LLM-generated workflow plans to spe… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__executor.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)

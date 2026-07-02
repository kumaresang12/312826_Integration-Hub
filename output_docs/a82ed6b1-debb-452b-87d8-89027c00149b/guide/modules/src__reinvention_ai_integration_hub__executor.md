# Module — `src/reinvention_ai_integration_hub/executor`

_Domain hint: `AI workflow orchestration / MCP tool execution`_

## Responsibility

Provides tool-matching logic that maps multi-step LLM-generated workflow plans to concrete MCP (Model Context Protocol) tool invocations. Exposes both a hardcoded matcher tailored for market-research demo scenarios and a dynamic LLM-driven matcher for general workflows, serving as the execution-planning layer that bridges high-level plans and callable MCP tools. The module is currently isolated in the dependency graph with no known internal consumers or dependents.

## Public surface

- `MCPToolMatcher`
- `DynamicMCPToolMatcher`

## Collaborators

- `core.mcp_connector`
- `models.chat_completion`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/executor/__init__.py` | This file serves as the package entry point for the executor module, providing lazy imports of MC… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |
| `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py` | This file provides tool-matching logic for mapping multi-step LLM-generated workflow plans to spe… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |

---

See also: [Modules index](index.md) — every module in this run.

# Module — `src/reinvention_ai_integration_hub/executor`

_Domain hint: `AI workflow orchestration / MCP tool selection for executing plan steps (market research automation)`_

## Responsibility

Provides tool-matching strategies for mapping workflow plan steps to concrete MCP (Model Context Protocol) tools within the executor pipeline. Offers both a static/hard-coded matcher tailored to market-research patterns and a dynamic LLM-driven semantic matcher with lexical fallbacks. Exposes these via lazy-loaded imports so consumers can retrieve them on demand.

## Public surface

- `MCPToolMatcher`
- `DynamicMCPToolMatcher`

## Collaborators

- `core.mcp_connector`
- `models.chat_completion`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/executor/__init__.py` | Provides lazy-loading module initialization for the executor package, specifically enabling on-de… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |
| `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py` | Provides tool-matching strategies that map workflow plan steps to specific MCP tools, either thro… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |

---

See also: [Modules index](index.md) — every module in this run.

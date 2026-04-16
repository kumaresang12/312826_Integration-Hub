"""
Executor Module (JB-side stub)

Retains only MCPToolMatcher / DynamicMCPToolMatcher for use during the
planning phase (workflow_plan_parser.py).

All execution logic has moved to execution_service.executor.
"""

__all__ = [
    "MCPToolMatcher",
    "DynamicMCPToolMatcher",
]


def __getattr__(name: str):
    if name in ("MCPToolMatcher", "DynamicMCPToolMatcher"):
        from .mcp_tool_matcher import MCPToolMatcher, DynamicMCPToolMatcher

        return {
            "MCPToolMatcher": MCPToolMatcher,
            "DynamicMCPToolMatcher": DynamicMCPToolMatcher,
        }[name]

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

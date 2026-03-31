"""
Health check ALL Integration Hub MCP tools directly against the local server.

Usage:
    # Make sure the hub is running first:
    python -m integration_hub

    # Then run this script:
    python helpers/test_hub_mcp_tools.py

How it works (scalable):
    - Connects to the local Hub MCP server and calls list_tools() at runtime.
    - Every tool that exists is tested — no need to add new tools manually.
    - Tools in HUB_KNOWN_INPUTS (config.py) use those inputs.
    - All other new tools are called with {} to verify reachability.

To support a new tool that needs specific params:
    Add it to HUB_KNOWN_INPUTS in helpers/config.py — that's it.

Notes:
    - Connects directly to http://127.0.0.1:8787/v2/mcp/ (bypasses LiteLLM).
    - "Error: no project found" / "not found" responses are EXPECTED for
      workflow/memory/execution tools when using dummy test values — it means
      the tool is reachable and behaving correctly.
"""
import httpx
import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from helpers.config import HUB_HEADERS, HUB_MCP_URL, HUB_KNOWN_INPUTS


async def run_checks() -> list[dict]:
    """Run health checks against all hub tools. Returns results list."""
    http_client = httpx.AsyncClient(
        verify=False,
        headers=HUB_HEADERS,
        timeout=15.0,
    )

    results = []
    print(f"Connecting to Hub MCP: {HUB_MCP_URL}\n")
    try:
        async with streamable_http_client(HUB_MCP_URL, http_client=http_client) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = (await session.list_tools()).tools
                print(f"Tools registered on Hub MCP: {len(tools)}\n")

                print(f"{'STATUS':<10} {'TOOL':<38} {'RESPONSE PREVIEW'}")
                print("=" * 100)

                for tool in tools:
                    name = tool.name
                    args = HUB_KNOWN_INPUTS.get(name, {})
                    try:
                        r = await session.call_tool(name, args)
                        if r.isError:
                            content = r.content[0] if r.content else None
                            err = (getattr(content, "text", str(content)) or "")[:70]
                            print(f"{'ERROR':<10} {name:<38} {err}")
                            results.append({"tool": name, "status": "error", "detail": err})
                        else:
                            content = r.content[0] if r.content else None
                            preview = (getattr(content, "text", None) or str(content) or "")[:60].replace("\n", " ")
                            print(f"{'✅ OK':<10} {name:<38} {preview}")
                            results.append({"tool": name, "status": "ok", "detail": preview})
                    except Exception as exc:
                        msg = str(exc)[:70]
                        print(f"{'❌ FAIL':<10} {name:<38} {msg}")
                        results.append({"tool": name, "status": "fail", "detail": msg})

    except Exception as exc:
        print(f"\nCould not connect to local Hub MCP: {exc}")
        print("Is the integration hub running?  →  python -m integration_hub")

    return results


if __name__ == "__main__":
    results = asyncio.run(run_checks())
    if results:
        ok     = sum(1 for r in results if r["status"] == "ok")
        errors = sum(1 for r in results if r["status"] in ("error", "fail"))
        print(f"\nSUMMARY — ✅ {ok} ok  |  ❌ {errors} errors  |  {len(results)} total")

"""
Health check ALL external MCP tools via the LiteLLM gateway.

Usage:
    python helpers/test_external_mcp_tools.py

How it works (scalable):
    - Connects to the gateway and calls list_tools() at runtime.
    - Every tool that exists is tested — no need to add new tools manually.
    - Tools in GATEWAY_KNOWN_INPUTS (config.py) use those inputs.
    - All other new tools are called with {} to verify reachability.
    - Tools in KNOWN_BROKEN (config.py) are flagged with a ⚠ note.

To support a new tool that needs specific params:
    Add it to GATEWAY_KNOWN_INPUTS in helpers/config.py — that's it.

Output:
    Table grouped by server showing ✅ OK / ⚠ KNOWN BROKEN / ERROR / MISSING.
"""
import httpx
import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from helpers.config import (
    LITELLM_KEY,
    GATEWAY_MCP_URL,
    GATEWAY_KNOWN_INPUTS,
    KNOWN_BROKEN,
)
from helpers.list_mcp_servers import fetch_servers, print_servers


async def run_checks() -> list[dict]:
    """Run health checks against all gateway tools. Returns results list."""
    http_client = httpx.AsyncClient(
        verify=False,
        headers={"Authorization": f"Bearer {LITELLM_KEY}"},
        timeout=45.0,
    )

    results = []
    print(f"Connecting to gateway: {GATEWAY_MCP_URL}\n")
    async with streamable_http_client(GATEWAY_MCP_URL, http_client=http_client) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            print(f"Tools discovered by gateway: {len(tools)}\n")

            print(f"{'STATUS':<12} {'SERVER':<20} {'TOOL':<40} {'RESPONSE PREVIEW'}")
            print("=" * 130)

            current_server = None
            for tool in tools:
                name = tool.name
                server = name.split("_-_")[0] if "_-_" in name else "unknown"
                short  = name.split("_-_", 1)[1] if "_-_" in name else name

                if server != current_server:
                    print()
                    current_server = server

                args = GATEWAY_KNOWN_INPUTS.get(name, {})

                if name in KNOWN_BROKEN:
                    reason = KNOWN_BROKEN[name]
                    print(f"{'⚠ KNOWN BRK':<12} {server:<20} {short:<40} {reason}")
                    results.append({"tool": name, "status": "known_broken", "detail": reason})
                    continue

                try:
                    r = await session.call_tool(name, args)
                    if r.isError:
                        content = r.content[0] if r.content else None
                        err = (getattr(content, "text", str(content)) or "")[:80]
                        print(f"{'ERROR':<12} {server:<20} {short:<40} {err}")
                        results.append({"tool": name, "status": "error", "detail": err})
                    else:
                        content = r.content[0] if r.content else None
                        preview = (getattr(content, "text", None) or str(content) or "")[:55].replace("\n", " ")
                        print(f"{'✅ OK':<12} {server:<20} {short:<40} {preview}")
                        results.append({"tool": name, "status": "ok", "detail": preview})
                except Exception as exc:
                    msg = str(exc)[:80]
                    print(f"{'❌ FAIL':<12} {server:<20} {short:<40} {msg}")
                    results.append({"tool": name, "status": "fail", "detail": msg})

    return results


async def main() -> list[dict]:
    # Print registered servers as context before running tool checks
    print("=" * 130)
    print("REGISTERED MCP SERVERS")
    print("=" * 130)
    print_servers(fetch_servers())
    print()
    print("=" * 130)
    print("TOOL HEALTH CHECK")
    print("=" * 130)
    return await run_checks()


if __name__ == "__main__":
    results = asyncio.run(main())

    ok     = sum(1 for r in results if r["status"] == "ok")
    broken = sum(1 for r in results if r["status"] == "known_broken")
    errors = sum(1 for r in results if r["status"] in ("error", "fail"))
    print(f"\nSUMMARY — ✅ {ok} ok  |  ⚠ {broken} known broken  |  ❌ {errors} errors  |  {len(results)} total")

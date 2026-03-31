"""
List all MCP servers registered on the LiteLLM gateway.

Usage:
    python helpers/list_mcp_servers.py                  # standalone
    from helpers.list_mcp_servers import fetch_servers  # programmatic

Output:
    Summary table + raw JSON of every registered server.
    New servers appear automatically — nothing to change here.
"""
import httpx
import json
from helpers.config import LITELLM_BASE, LITELLM_HEADERS


def fetch_servers(client: httpx.Client | None = None) -> list[dict]:
    """Return the list of registered MCP servers from LiteLLM.

    Accepts an optional existing httpx.Client for reuse; creates one if omitted.
    """
    _owns_client = client is None
    if _owns_client:
        client = httpx.Client(verify=False)
    try:
        resp = client.get(
            f"{LITELLM_BASE}/v1/mcp/server",
            headers=LITELLM_HEADERS,
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()
    finally:
        if _owns_client:
            client.close()


def print_servers(servers: list[dict]) -> None:
    print(f"Total MCP servers registered: {len(servers)}\n")
    for s in servers:
        tools = s.get("allowed_tools")
        print(f"  Name      : {s.get('server_name')}")
        print(f"  Transport : {s.get('transport')}")
        print(f"  URL       : {s.get('url') or s.get('command')}")
        print(f"  Tools     : {len(tools)} allowed" if tools else "  Tools     : all")
        print()
    print("=== RAW JSON ===")
    print(json.dumps(servers, indent=2))


if __name__ == "__main__":
    print_servers(fetch_servers())

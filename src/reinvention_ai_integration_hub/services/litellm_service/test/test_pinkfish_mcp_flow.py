"""
PinkFish MCP Flow Test
1. Discovers all tools available on the PinkFish MCP server via LiteLLM's /v1/mcp/server API.
2. Lists each tool with its name and description.
3. Executes a positive LLM flow using an Anthropic model that has access to PinkFish tools
   via LiteLLM's pass-through MCP tool calling.

Prerequisites:
  1. docker compose up -d  (from services/litellm_service/)
  2. PINKFISH_MCP_URL and PINKFISH_MCP_API_KEY set in services/litellm_service/.env
  3. sync_config_to_db.py must have run (mcp-sync container does this automatically)
  4. ANTHROPIC_API_KEY set (used as the LLM that calls PinkFish tools)

Run:
  python test_pinkfish_mcp_flow.py
  python test_pinkfish_mcp_flow.py --model claude-3-haiku --list-tools-only
"""

import argparse
import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

PROXY_URL = os.getenv("LITELLM_PROXY_URL", "http://localhost:4000")
API_KEY = os.getenv("LITELLM_MASTER_KEY", "sk-1234")
HEADERS = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}


# ---------------------------------------------------------------------------
# 1. Discover PinkFish tools registered in LiteLLM
# ---------------------------------------------------------------------------

def list_mcp_servers() -> list[dict]:
    """Return all MCP servers registered in LiteLLM."""
    resp = requests.get(f"{PROXY_URL}/v1/mcp/server", headers=HEADERS, timeout=15)
    resp.raise_for_status()
    return resp.json()


def list_mcp_tools(server_name: str) -> list[dict]:
    """Return tools exposed by a specific MCP server.

    LiteLLM exposes all tools at /v1/mcp/tools; filter by server_name prefix.
    """
    resp = requests.get(f"{PROXY_URL}/v1/mcp/tools", headers=HEADERS, timeout=15)
    resp.raise_for_status()
    all_tools = resp.json().get("tools", [])
    # Tools from this server are prefixed with "<server_name>-"
    prefix = f"{server_name}-"
    return [t for t in all_tools if t.get("name", "").startswith(prefix)]


def discover_pinkfish_tools() -> tuple[str | None, list[dict]]:
    """
    Find the PinkFish MCP server in LiteLLM and return (server_name, tools).
    Returns (None, []) if not found.
    """
    print("\n--- Discovering MCP Servers ---")
    try:
        servers = list_mcp_servers()
    except requests.RequestException as exc:
        print(f"  ❌ Could not reach proxy: {exc}")
        return None, []

    pinkfish_server = None
    for s in servers:
        name = s.get("server_name", "")
        print(f"  • {name}  (alias={s.get('alias', '-')})")
        if "pinkfish" in name.lower() or "pinkfish" in s.get("alias", "").lower():
            pinkfish_server = name

    if not pinkfish_server:
        print("\n  ⚠️  No PinkFish server found in LiteLLM.")
        print("     Check that PINKFISH_MCP_URL / PINKFISH_MCP_API_KEY are set")
        print("     and that the mcp-sync container ran successfully.")
        return None, []

    print(f"\n--- Tools on '{pinkfish_server}' ---")
    try:
        tools = list_mcp_tools(pinkfish_server)
    except requests.RequestException as exc:
        print(f"  ❌ Could not fetch tools: {exc}")
        return pinkfish_server, []

    if not tools:
        print("  (no tools returned)")
    for t in tools:
        name = t.get("name", "?")
        desc = t.get("description", "")
        print(f"  🔧 {name}")
        if desc:
            print(f"     {desc[:120]}")

    return pinkfish_server, tools


# ---------------------------------------------------------------------------
# 2. Positive LLM flow using PinkFish tools
# ---------------------------------------------------------------------------

def run_tool_flow(model: str, tools: list[dict]) -> None:
    """
    Send a chat/completions request to LiteLLM, passing PinkFish tools.
    The LLM will decide which tool to call and LiteLLM routes it to PinkFish MCP.
    """
    print(f"\n--- LLM Tool-Calling Flow (model={model}) ---")

    # Build tool definitions in OpenAI format from MCP tool metadata
    openai_tools = []
    for t in tools:
        openai_tools.append(
            {
                "type": "function",
                "function": {
                    "name": t.get("name"),
                    "description": t.get("description", ""),
                    "parameters": t.get("inputSchema", {"type": "object", "properties": {}}),
                },
            }
        )

    if not openai_tools:
        print("  ⚠️  No tools to pass — skipping tool-calling flow.")
        return

    print(f"  Passing {len(openai_tools)} PinkFish tool(s) to the LLM.")

    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": (
                    "Use the available PinkFish tools to help me. "
                    "First, tell me what tools you have access to (by name and one-line description). "
                    "Then pick the most relevant one and describe what task you would use it for."
                ),
            }
        ],
        "tools": openai_tools,
        "tool_choice": "auto",
        "max_tokens": 512,
        "temperature": 0.3,
    }

    resp = requests.post(
        f"{PROXY_URL}/v1/chat/completions",
        headers=HEADERS,
        json=payload,
        timeout=60,
    )
    resp.raise_for_status()
    data = resp.json()

    choice = data["choices"][0]
    finish_reason = choice.get("finish_reason")
    message = choice["message"]

    if finish_reason == "tool_calls" and message.get("tool_calls"):
        print("\n✅ SUCCESS — LLM chose to call a PinkFish tool:")
        for tc in message["tool_calls"]:
            fn = tc["function"]
            print(f"  Tool      : {fn['name']}")
            try:
                args = json.loads(fn.get("arguments", "{}"))
                print(f"  Arguments : {json.dumps(args, indent=4)}")
            except json.JSONDecodeError:
                print(f"  Arguments : {fn.get('arguments')}")
    elif message.get("content"):
        print("\n✅ SUCCESS — LLM responded with text (no tool call triggered):")
        print(f"  {message['content'][:600]}")
    else:
        print(f"\n⚠️  Unexpected finish_reason: {finish_reason}")

    usage = data.get("usage", {})
    print(
        f"\n  Tokens: prompt={usage.get('prompt_tokens', '?')},"
        f" completion={usage.get('completion_tokens', '?')}"
    )


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="PinkFish MCP flow test")
    parser.add_argument(
        "--model",
        default=os.getenv("TEST_PINKFISH_MODEL", "claude-3-haiku"),
        help="LiteLLM model name to drive the tool-calling flow (default: claude-3-haiku)",
    )
    parser.add_argument(
        "--proxy-url",
        default=os.getenv("LITELLM_PROXY_URL", "http://localhost:4000"),
    )
    parser.add_argument(
        "--api-key",
        default=os.getenv("LITELLM_MASTER_KEY", "sk-1234"),
    )
    parser.add_argument(
        "--list-tools-only",
        action="store_true",
        help="Only discover and print tools, skip the LLM flow",
    )
    args = parser.parse_args()

    # Override globals if CLI args differ
    PROXY_URL = args.proxy_url
    API_KEY = args.api_key
    HEADERS["Authorization"] = f"Bearer {API_KEY}"

    print("\n" + "=" * 60)
    print("PinkFish MCP Flow Test")
    print("=" * 60)
    print(f"  Proxy : {PROXY_URL}")

    server_name, tools = discover_pinkfish_tools()

    if not args.list_tools_only and tools:
        run_tool_flow(model=args.model, tools=tools)
    elif not args.list_tools_only and not tools:
        print("\n❌ Cannot run LLM flow — no PinkFish tools discovered.")
        sys.exit(1)

    print("\n" + "=" * 60 + "\n")

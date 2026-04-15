#!/usr/bin/env python3
"""
Sync MCP servers from config.yaml to LiteLLM database.

Strategy:
  LiteLLM auto-creates stable hex-ID entries in the DB (and memory) from the
  mcp_servers: block in config.yaml at every startup. This script runs AFTER
  litellm is healthy and:
    1. Tags those hex entries with source=config so they are tracked.
    2. Removes DB entries for servers deleted from config.yaml.
    3. Deduplicates — keeps exactly one entry per server_name.
    4. Warms the in-process tool cache so tools appear in the UI immediately.

  No HTTP POST/PUT is made to create new entries; that avoids the duplicate
  UUID vs hex-ID entries that plagued the previous approach.
"""

import asyncio
import json
import os
from datetime import UTC, datetime
from pathlib import Path

import httpx
import yaml

LITELLM_URL = os.getenv("LITELLM_PROXY_URL", "http://litellm:4000")
LITELLM_API_KEY = os.getenv("LITELLM_API_KEY") or os.getenv("LITELLM_PROXY_API_KEY", "sk-12345")
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres123@postgres:5432/litellm_db")
CONFIG_PATH = Path(__file__).parent / "server/config.yaml"


def run_db_sync():
    """
    Directly sync the DB without HTTP calls:
      1. Remove config-sourced servers no longer in config.yaml.
      2. Tag all config-named servers with source=config in mcp_info.
      3. Deduplicate — keep exactly one entry per server_name.
    """
    try:
        import psycopg2
    except ImportError:
        print(" psycopg2 not available, skipping DB sync")
        return

    with open(CONFIG_PATH) as f:
        config = yaml.safe_load(f)

    mcp_servers = config.get("mcp_servers", {})
    config_names = list(mcp_servers.keys())
    print(f"\n Running DB sync for {len(config_names)} config server(s)...")

    try:
        conn = psycopg2.connect(DATABASE_URL)
        conn.autocommit = True
        cur = conn.cursor()

        # 1. Remove config-sourced servers no longer in config.yaml
        if config_names:
            cur.execute(
                """DELETE FROM "LiteLLM_MCPServerTable"
                   WHERE (mcp_info->>'source') = 'config'
                     AND server_name NOT IN %s""",
                (tuple(config_names),),
            )
        else:
            cur.execute("DELETE FROM \"LiteLLM_MCPServerTable\" WHERE (mcp_info->>'source') = 'config'")
        if cur.rowcount:
            print(f"   \u2713 Removed {cur.rowcount} stale server(s) deleted from config")

        # 2. Tag all DB entries matching config names as source=config
        synced_at = datetime.now(UTC).isoformat()
        tagged = 0
        for name in config_names:
            cur.execute(
                """UPDATE "LiteLLM_MCPServerTable"
                   SET mcp_info = COALESCE(mcp_info, '{}')::jsonb || %s::jsonb
                   WHERE server_name = %s""",
                (json.dumps({"source": "config", "synced_at": synced_at}), name),
            )
            tagged += cur.rowcount
        print(f"   \u2713 Tagged {tagged} DB row(s) as source=config")

        # 3. Deduplicate — keep the row with source=config; then by created_at desc
        cur.execute(
            """DELETE FROM "LiteLLM_MCPServerTable"
               WHERE server_id IN (
                   SELECT server_id FROM (
                       SELECT server_id,
                              ROW_NUMBER() OVER (
                                  PARTITION BY server_name
                                  ORDER BY (mcp_info->>'source' = 'config') DESC,
                                           created_at DESC NULLS LAST
                              ) AS rn
                       FROM "LiteLLM_MCPServerTable"
                   ) t WHERE rn > 1
               )"""
        )
        if cur.rowcount:
            print(f"   \u2713 Removed {cur.rowcount} duplicate(s)")
        else:
            print("   \u2713 No duplicates")

        # Report final state
        cur.execute('SELECT server_name, server_id FROM "LiteLLM_MCPServerTable" ORDER BY server_name')
        rows = cur.fetchall()
        print(f"\n   DB now has {len(rows)} MCP server(s):")
        for name, sid in rows:
            print(f"     {name}: {sid}")

        cur.close()
        conn.close()
    except Exception as e:
        print(f" DB sync error: {e}")
        raise


async def warm_tool_cache():
    """
    Call GET /v1/mcp/tools to populate litellm's in-process tool cache so tools
    appear in the UI immediately. Retries up to 6 times (5s gap) in case
    OAuth token fetches are still in flight.
    """
    print("\n Warming tool cache...")
    async with httpx.AsyncClient(timeout=60.0) as client:
        for attempt in range(1, 7):
            try:
                response = await client.get(
                    f"{LITELLM_URL}/v1/mcp/tools",
                    headers={"Authorization": f"Bearer {LITELLM_API_KEY}"},
                )
                response.raise_for_status()
                tools = response.json().get("tools", [])
                if tools:
                    from collections import Counter
                    prefixes = Counter(
                        t["name"].split("__")[0] for t in tools if "__" in t["name"]
                    )
                    print(f"   \u2713 {len(tools)} tools cached across {len(prefixes)} server(s)")
                    for prefix, count in sorted(prefixes.items()):
                        print(f"     {prefix}: {count}")
                    return
                print(f"   Attempt {attempt}/6: 0 tools returned, retrying in 5s...")
            except Exception as e:
                print(f"   Attempt {attempt}/6: {e}, retrying in 5s...")
            await asyncio.sleep(5)
    print("   Tool cache warming incomplete — tools may load lazily on first request")


if __name__ == "__main__":
    run_db_sync()
    asyncio.run(warm_tool_cache())

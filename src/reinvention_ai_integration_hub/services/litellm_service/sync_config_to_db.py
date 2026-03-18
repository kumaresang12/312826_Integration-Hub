#!/usr/bin/env python3
"""
Sync MCP servers from config.yaml to LiteLLM database.

This script reads config.yaml and syncs MCP servers to the database:
- Adds new servers from config with mcp_info.source = "config" for tracking
- Updates existing config-sourced servers
- Removes config-sourced servers that were deleted from config.yaml
- Preserves user-added servers (those without source: "config" in mcp_info)

Usage:
    python sync_config_to_db.py
"""

import asyncio
import os
from datetime import UTC, datetime
from pathlib import Path

import httpx
import yaml

LITELLM_URL = os.getenv("LITELLM_PROXY_URL", "http://litellm:4000")
LITELLM_API_KEY = os.getenv("LITELLM_PROXY_API_KEY", "sk-1234")
CONFIG_PATH = Path(__file__).parent / "server/config.yaml"


async def sync_mcp_servers_to_db():
    """
    Sync MCP servers from config.yaml to database.

    Flow:
    1. GET all existing servers from DB
    2. DELETE config-sourced servers that are no longer in config.yaml
    3. PUT (upsert) servers from config.yaml
    """

    # Read config.yaml
    with open(CONFIG_PATH) as f:
        config = yaml.safe_load(f)

    mcp_servers = config.get("mcp_servers", {})
    config_server_names = set(mcp_servers.keys())

    print(f"Config has {len(mcp_servers)} MCP server(s)")

    async with httpx.AsyncClient(timeout=30.0) as client:
        # Step 1: Get all existing servers from database
        print("\n Fetching existing servers from database...")
        try:
            response = await client.get(
                f"{LITELLM_URL}/v1/mcp/server",
                headers={"Authorization": f"Bearer {LITELLM_API_KEY}"},
            )
            response.raise_for_status()
            db_servers = response.json()
            print(f"   Found {len(db_servers)} existing server(s) in database")
        except Exception as e:
            print(f" Failed to fetch existing servers: {e}")
            return

        # Step 2: Delete config-sourced servers that are no longer in config
        print("\n  Checking for servers to remove...")
        deleted_count = 0
        for db_server in db_servers:
            server_name = db_server.get("server_name")
            server_id = db_server.get("server_id")
            mcp_info = db_server.get("mcp_info", {})
            source = mcp_info.get("source") if isinstance(mcp_info, dict) else None

            # Only delete if:
            # 1. Server was sourced from config (has source: "config" in mcp_info)
            # 2. Server is no longer in current config.yaml
            if source == "config" and server_name not in config_server_names:
                print(f"  Deleting '{server_name}' (removed from config)")
                try:
                    delete_response = await client.delete(
                        f"{LITELLM_URL}/v1/mcp/server/{server_id}",
                        headers={"Authorization": f"Bearer {LITELLM_API_KEY}"},
                    )
                    delete_response.raise_for_status()
                    deleted_count += 1
                    print(" Deleted successfully")
                except Exception as e:
                    print(f" Failed to delete: {e}")

        if deleted_count == 0:
            print(" No servers to remove")

        # Step 3: Add or update servers from config
        print("\n Syncing servers from config to database...")
        synced_count = 0
        for server_name, server_config in mcp_servers.items():
            print(f"\n Processing: {server_name}")

            # Prepare payload
            mcp_info = server_config.get("mcp_info", {})
            # Add source tracking to mcp_info
            mcp_info.update(
                {
                    "source": "config",
                    "synced_at": datetime.now(UTC).isoformat(),
                }
            )

            payload = {
                "server_name": server_name,
                "url": server_config.get("url", ""),
                "alias": server_config.get("alias"),
                "command": server_config.get("command", ""),
                "args": server_config.get("args", []),
                "env": server_config.get("env", {}),
                "transport": server_config.get("transport", "http"),
                "auth_type": server_config.get("auth_type"),
                "authentication_token": server_config.get("authentication_token"),
                "allowed_tools": server_config.get("allowed_tools"),
                "disallowed_tools": server_config.get("disallowed_tools"),
                "allowed_params": server_config.get("allowed_params"),
                "access_groups": server_config.get("access_groups"),
                "mcp_info": mcp_info,
                "extra_headers": server_config.get("extra_headers"),
            }

            # Remove None values
            payload = {k: v for k, v in payload.items() if v is not None}

            # Check if server already exists
            existing_server = next(
                (s for s in db_servers if s.get("server_name") == server_name), None
            )

            try:
                if existing_server:
                    # Update existing server with PUT
                    server_id = existing_server.get("server_id")
                    payload["server_id"] = server_id

                    try:
                        response = await client.put(
                            f"{LITELLM_URL}/v1/mcp/server",
                            headers={"Authorization": f"Bearer {LITELLM_API_KEY}"},
                            json=payload,
                        )
                        response.raise_for_status()
                        print(f" Updated (ID: {server_id})")
                        synced_count += 1
                    except httpx.HTTPStatusError as e:
                        if e.response.status_code == 404:
                            # Server exists in GET but not in PUT - recreate it
                            print("  Server exists but can't update (404), recreating...")
                            payload.pop("server_id", None)  # Remove server_id for POST
                            response = await client.post(
                                f"{LITELLM_URL}/v1/mcp/server",
                                headers={"Authorization": f"Bearer {LITELLM_API_KEY}"},
                                json=payload,
                            )
                            response.raise_for_status()
                            result = response.json()
                            server_id = result.get("server_id", "N/A")
                            print(f" Created (ID: {server_id})")
                            synced_count += 1
                        else:
                            raise
                else:
                    # Create new server with POST
                    response = await client.post(
                        f"{LITELLM_URL}/v1/mcp/server",
                        headers={"Authorization": f"Bearer {LITELLM_API_KEY}"},
                        json=payload,
                    )
                    response.raise_for_status()
                    result = response.json()
                    server_id = result.get("server_id", "N/A")
                    print(f" Created (ID: {server_id})")
                    synced_count += 1

            except httpx.HTTPStatusError as e:
                print(f" Failed: HTTP {e.response.status_code}")
                print(f"         Error: {e.response.text}")
            except Exception as e:
                print(f" Failed: {e}")

        print(f"\n{'=' * 60}")
        print(" Sync complete!")
        print(f"   Deleted: {deleted_count} server(s)")
        print(f"   Synced:  {synced_count} server(s)")
        print(f"{'=' * 60}")


if __name__ == "__main__":
    asyncio.run(sync_mcp_servers_to_db())

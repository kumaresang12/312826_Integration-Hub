"""Direct upstream test: does RAG_COMPLETION honour node_name with Turbopuffer?

Bypasses EM. Requires upstream cognee with:
  VECTOR_DB_PROVIDER=turbopuffer
  TURBOPUFFER_API_KEY=...
  TURBOPUFFER_REGION=...

Logs in, then runs RAG_COMPLETION with ``only_context=True`` twice: scoped to
an app_id and unscoped. Adjust DATASET / QUERY / node_name for your test data.
"""
from __future__ import annotations

import json
import os
import sys

import httpx

BASE = os.getenv("COGNEE_UPSTREAM_URL", "http://localhost:8091")
EMAIL = os.getenv("COGNEE_TEST_EMAIL", "enterprise_memory@cognee.example.com")
PASSWORD = os.getenv("COGNEE_TEST_PASSWORD", "enterprise_memory_password_change_me")
DATASET = os.getenv("COGNEE_TEST_DATASET", "RFP")
QUERY = os.getenv("COGNEE_TEST_QUERY", "What is the evaluation criteria ?")
NODE_NAME = os.getenv("COGNEE_TEST_NODE_NAME", "AIG")


def login(client: httpx.Client) -> str:
    r = client.post(
        "/api/v1/auth/login",
        data={"username": EMAIL, "password": PASSWORD},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    r.raise_for_status()
    return r.json()["access_token"]


def run(client: httpx.Client, token: str, node_name) -> None:
    body = {
        "query": QUERY,
        "search_type": "RAG_COMPLETION",
        "datasets": [DATASET],
        "top_k": 10,
        "only_context": True,
    }
    if node_name is not None:
        body["node_name"] = node_name
    r = client.post(
        "/api/v1/search",
        json=body,
        headers={"Authorization": f"Bearer {token}"},
    )
    print(f"\n===== node_name={node_name!r} -> HTTP {r.status_code} =====")
    try:
        payload = r.json()
    except Exception:
        print(r.text[:500])
        return
    text = json.dumps(payload)
    print("---- raw (first 900 chars) ----")
    print(text[:900])


def main() -> None:
    with httpx.Client(base_url=BASE, timeout=120.0, verify=False) as client:
        token = login(client)
        print("logged in OK")
        run(client, token, [NODE_NAME])
        run(client, token, None)


if __name__ == "__main__":
    try:
        main()
    except httpx.HTTPError as exc:
        print(f"HTTP error: {exc}", file=sys.stderr)
        sys.exit(1)

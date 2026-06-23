"""Direct upstream test: does RAG_COMPLETION honour node_name (app_id)?

Bypasses EM. Logs in as the EM service account, then runs RAG_COMPLETION with
``only_context=True`` (returns the retrieved chunks, not an LLM answer) twice:
once scoped to app_id=AIG, once unscoped. If the patch works, the AIG run must
contain ONLY the AIG RFP text, never VASANTHAPURI.
"""
from __future__ import annotations

import json
import httpx

BASE = "http://localhost:8091"
EMAIL = "enterprise_memory@cognee.example.com"
PASSWORD = "enterprise_memory_password_change_me"
DATASET = "RFP"
QUERY = "What is the evaluation criteria ?"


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
    has_aig = "Claims Processing" in text or "AIG" in text
    has_vas = "VASANTHAPUR" in text or "Smart City" in text or "Citizen" in text
    print(f"contains AIG markers={has_aig}  contains VASANTHAPURI markers={has_vas}")
    print("---- raw (first 900 chars) ----")
    print(text[:900])


def main() -> None:
    with httpx.Client(base_url=BASE, timeout=120.0, verify=False) as client:
        token = login(client)
        print("logged in OK")
        run(client, token, ["AIG"])
        run(client, token, None)


if __name__ == "__main__":
    main()

"""Compare what RAG_COMPLETION vs GRAPH_COMPLETION retrieve for one query.

Both scoped to app_id=AIG, only_context=True (raw retrieved context, not an LLM
answer). Tells us whether the "evaluation criteria" content is even retrievable
for the AIG NodeSet, and which retriever surfaces it.
"""
from __future__ import annotations

import json
import httpx

BASE = "http://localhost:8091"
EMAIL = "enterprise_memory@cognee.example.com"
PASSWORD = "enterprise_memory_password_change_me"
DATASET = "RFP"
QUERY = "What is the evaluation criteria ?"
APP = ["VASANTHAPURI"]
# Markers that only appear in VASANTHAPURI's detailed Technical Evaluation Matrix.
MARKERS = ("marks", "smart city experience", "qcbs", "consortium strength")


def login(client: httpx.Client) -> str:
    r = client.post(
        "/api/v1/auth/login",
        data={"username": EMAIL, "password": PASSWORD},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    r.raise_for_status()
    return r.json()["access_token"]


def run(client: httpx.Client, token: str, search_type: str, top_k: int) -> None:
    body = {
        "query": QUERY,
        "search_type": search_type,
        "datasets": [DATASET],
        "node_name": APP,
        "top_k": top_k,
        "only_context": True,
    }
    r = client.post(
        "/api/v1/search", json=body, headers={"Authorization": f"Bearer {token}"}
    )
    print(f"\n===== {search_type} top_k={top_k} -> HTTP {r.status_code} =====")
    try:
        payload = r.json()
    except Exception:
        print(r.text[:800])
        return
    text = json.dumps(payload, ensure_ascii=True)
    low = text.lower()
    hits = {m: (m in low) for m in MARKERS}
    print(f"len(context)={len(text)}  matrix markers -> {hits}")


def main() -> None:
    with httpx.Client(base_url=BASE, timeout=180.0, verify=False) as client:
        token = login(client)
        print("logged in OK")
        run(client, token, "RAG_COMPLETION", 10)
        run(client, token, "GRAPH_COMPLETION", 30)
        run(client, token, "GRAPH_COMPLETION", 60)


if __name__ == "__main__":
    main()

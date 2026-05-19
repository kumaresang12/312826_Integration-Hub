"""Quick test: Search ServiceNow KB and knowledge sources for 'application outage'."""

import asyncio
import os

import httpx
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

SERVICENOW_INSTANCE_URL = os.getenv("SERVICENOW_INSTANCE_URL", "").rstrip("/")
SERVICENOW_USERNAME = os.getenv("SERVICENOW_USERNAME", "admin")
SERVICENOW_PASSWORD = os.getenv("SERVICENOW_PASSWORD", "")


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        base_url=SERVICENOW_INSTANCE_URL,
        auth=(SERVICENOW_USERNAME, SERVICENOW_PASSWORD),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        timeout=30.0,
    )


async def main():
    query = "application outage"
    print(f'Searching ServiceNow for: "{query}"')
    print(f"Instance: {SERVICENOW_INSTANCE_URL}\n")

    async with _client() as client:

        # 1. Knowledge Base articles
        print("=" * 60)
        print("KB Articles (kb_knowledge)")
        print("=" * 60)
        r = await client.get("/api/now/table/kb_knowledge", params={
            "sysparm_query": f"short_descriptionLIKE{query}^ORtextLIKE{query}^ORkeywordsLIKE{query}",
            "sysparm_limit": 10,
            "sysparm_display_value": "true",
            "sysparm_fields": "number,short_description,text,category,author,sys_created_on,workflow_state",
        })
        print(f"Status: {r.status_code}")
        articles = r.json().get("result", [])
        print(f"Found: {len(articles)} articles\n")
        for i, a in enumerate(articles[:5]):
            print(f"  [{i+1}] {a.get('number','N/A')} | {a.get('workflow_state','')} | {a.get('short_description','')[:80]}")
            text = a.get("text", "")[:200].replace("\n", " ")
            print(f"      {text}\n")

        # Broader search if nothing found
        if not articles:
            print("  No KB articles with exact match. Trying broader terms...\n")
            r2 = await client.get("/api/now/table/kb_knowledge", params={
                "sysparm_query": "short_descriptionLIKEoutage^ORtextLIKEoutage^ORshort_descriptionLIKEdowntime^ORtextLIKEdowntime^ORshort_descriptionLIKEapplication^ORtextLIKEapplication",
                "sysparm_limit": 10,
                "sysparm_display_value": "true",
                "sysparm_fields": "number,short_description,category,workflow_state",
            })
            articles2 = r2.json().get("result", [])
            print(f"  Broader search found: {len(articles2)} articles\n")
            for i, a in enumerate(articles2[:10]):
                print(f"  [{i+1}] {a.get('number','N/A')} | {a.get('workflow_state','')} | {a.get('short_description','')[:80]}")

        # 2. Similar resolved incidents
        print(f"\n{'=' * 60}")
        print("Similar Resolved Incidents (state=Resolved or Closed)")
        print("=" * 60)
        r3 = await client.get("/api/now/table/incident", params={
            "sysparm_query": "short_descriptionLIKEoutage^ORshort_descriptionLIKEapplication down^ORshort_descriptionLIKEapplication error^stateIN6,7",
            "sysparm_limit": 10,
            "sysparm_display_value": "true",
            "sysparm_fields": "number,short_description,close_notes,close_code,resolved_at,category,priority",
        })
        incidents = r3.json().get("result", [])
        print(f"Found: {len(incidents)} resolved incidents\n")
        for i, inc in enumerate(incidents[:10]):
            print(f"  [{i+1}] {inc.get('number')} | P{inc.get('priority','?')} | {inc.get('short_description','')[:70]}")
            print(f"      Close Code: {inc.get('close_code','N/A')}")
            print(f"      Close Notes: {inc.get('close_notes','N/A')[:150]}")
            print()

        # 3. Problem records / Known errors
        print("=" * 60)
        print("Known Errors / Problem Records")
        print("=" * 60)
        r4 = await client.get("/api/now/table/problem", params={
            "sysparm_query": "short_descriptionLIKEoutage^ORshort_descriptionLIKEapplication",
            "sysparm_limit": 10,
            "sysparm_display_value": "true",
            "sysparm_fields": "number,short_description,known_error,fix_notes,workaround,state,priority",
        })
        problems = r4.json().get("result", [])
        print(f"Found: {len(problems)} problem records\n")
        for i, p in enumerate(problems[:5]):
            print(f"  [{i+1}] {p.get('number')} | {p.get('state','')} | {p.get('short_description','')[:70]}")
            print(f"      Known Error: {p.get('known_error','N/A')}")
            print(f"      Workaround: {(p.get('workaround') or 'N/A')[:150]}")
            print(f"      Fix Notes: {(p.get('fix_notes') or 'N/A')[:150]}")
            print()

        # 4. CMDB - affected CIs
        print("=" * 60)
        print("CMDB - Application CIs")
        print("=" * 60)
        r5 = await client.get("/api/now/table/cmdb_ci_service", params={
            "sysparm_limit": 5,
            "sysparm_display_value": "true",
            "sysparm_fields": "name,operational_status,sys_class_name,used_for",
        })
        cis = r5.json().get("result", [])
        print(f"Found: {len(cis)} service CIs\n")
        for i, ci in enumerate(cis[:5]):
            print(f"  [{i+1}] {ci.get('name','N/A')} | Status: {ci.get('operational_status','N/A')} | Class: {ci.get('sys_class_name','')}")

    print(f"\n{'=' * 60}")
    print("SEARCH COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())

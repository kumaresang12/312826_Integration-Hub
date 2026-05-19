"""Test client for ServiceNow API integration via ITSM Orchestrator's TicketRetriever.

Tests:
1. Get incident details by number
2. Get incident comments/work notes
3. Search ServiceNow Knowledge Base for similar articles
"""

import asyncio
import os
import sys

import httpx
from dotenv import load_dotenv

# Load .env from project root
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

SERVICENOW_INSTANCE_URL = os.getenv("SERVICENOW_INSTANCE_URL", "").rstrip("/")
SERVICENOW_USERNAME = os.getenv("SERVICENOW_USERNAME", "admin")
SERVICENOW_PASSWORD = os.getenv("SERVICENOW_PASSWORD", "")


def _get_client() -> httpx.AsyncClient:
    """Create async HTTP client with ServiceNow basic auth."""
    return httpx.AsyncClient(
        base_url=SERVICENOW_INSTANCE_URL,
        auth=(SERVICENOW_USERNAME, SERVICENOW_PASSWORD),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        timeout=30.0,
    )


# ─── Test 1: Get Incident Details ─────────────────────────────────────────────


async def test_get_incident(incident_number: str) -> dict:
    """Fetch incident details from ServiceNow Table API."""
    print(f"\n{'='*60}")
    print(f"TEST 1: Get Incident Details — {incident_number}")
    print(f"{'='*60}")

    async with _get_client() as client:
        response = await client.get(
            "/api/now/table/incident",
            params={
                "sysparm_query": f"number={incident_number}",
                "sysparm_limit": 1,
                "sysparm_display_value": "true",
            },
        )

        print(f"Status: {response.status_code}")

        if response.status_code == 401:
            print("ERROR: Authentication failed. Check SERVICENOW_USERNAME/PASSWORD in .env")
            return {}

        response.raise_for_status()
        data = response.json()
        results = data.get("result", [])

        if not results:
            print(f"WARNING: Incident {incident_number} not found")
            return {}

        incident = results[0]
        print(f"\n  Number:           {incident.get('number')}")
        print(f"  Short Description:{incident.get('short_description')}")
        print(f"  State:            {incident.get('state')}")
        print(f"  Priority:         {incident.get('priority')}")
        print(f"  Category:         {incident.get('category')}")
        print(f"  Assignment Group: {incident.get('assignment_group')}")
        print(f"  Assigned To:      {incident.get('assigned_to')}")
        print(f"  Opened At:        {incident.get('opened_at')}")
        print(f"  Description:      {incident.get('description', '')[:200]}")
        print(f"\n  ✓ Incident retrieved successfully")
        return incident


# ─── Test 2: Get Incident Comments ────────────────────────────────────────────


async def test_get_comments(incident_number: str) -> list:
    """Fetch work notes and comments for an incident."""
    print(f"\n{'='*60}")
    print(f"TEST 2: Get Incident Comments — {incident_number}")
    print(f"{'='*60}")

    async with _get_client() as client:
        # First get sys_id
        inc_response = await client.get(
            "/api/now/table/incident",
            params={
                "sysparm_query": f"number={incident_number}",
                "sysparm_limit": 1,
                "sysparm_fields": "sys_id,number",
            },
        )
        inc_response.raise_for_status()
        inc_data = inc_response.json()
        results = inc_data.get("result", [])

        if not results:
            print(f"WARNING: Incident {incident_number} not found")
            return []

        sys_id = results[0]["sys_id"]
        print(f"  sys_id: {sys_id}")

        # Fetch journal entries
        journal_response = await client.get(
            "/api/now/table/sys_journal_field",
            params={
                "sysparm_query": f"element_id={sys_id}^ORDERBYDESCsys_created_on",
                "sysparm_limit": 20,
                "sysparm_display_value": "true",
            },
        )
        journal_response.raise_for_status()
        journal_data = journal_response.json()
        entries = journal_data.get("result", [])

        print(f"  Found {len(entries)} journal entries\n")
        for i, entry in enumerate(entries[:5]):
            entry_type = entry.get("element", "unknown")
            created = entry.get("sys_created_on", "")
            created_by = entry.get("sys_created_by", "")
            value = entry.get("value", "")[:150]
            print(f"  [{i+1}] {entry_type} | {created} | by {created_by}")
            print(f"      {value}")
            print()

        if entries:
            print(f"  ✓ Comments retrieved successfully ({len(entries)} entries)")
        else:
            print(f"  ⚠ No comments found (incident may not have journal entries)")
        return entries


# ─── Test 3: Search Knowledge Base ────────────────────────────────────────────


async def test_search_knowledge_base(query: str) -> list:
    """Search ServiceNow Knowledge Base articles for similar issues."""
    print(f"\n{'='*60}")
    print(f"TEST 3: Search Knowledge Base")
    print(f"  Query: {query[:80]}")
    print(f"{'='*60}")

    async with _get_client() as client:
        # Use the Knowledge API (kb_knowledge table)
        response = await client.get(
            "/api/now/table/kb_knowledge",
            params={
                "sysparm_query": f"short_descriptionLIKE{query}^ORtextLIKE{query}^workflow_state=published",
                "sysparm_limit": 10,
                "sysparm_display_value": "true",
                "sysparm_fields": "number,short_description,text,sys_created_on,category,author",
            },
        )

        print(f"  Status: {response.status_code}")
        response.raise_for_status()
        data = response.json()
        articles = data.get("result", [])

        print(f"  Found {len(articles)} knowledge articles\n")
        for i, article in enumerate(articles[:5]):
            print(f"  [{i+1}] {article.get('number', 'N/A')} — {article.get('short_description', 'N/A')[:100]}")
            print(f"      Category: {article.get('category', 'N/A')}")
            text_preview = article.get("text", "")[:150].replace("\n", " ")
            print(f"      Preview: {text_preview}")
            print()

        if articles:
            print(f"  ✓ Knowledge base search successful ({len(articles)} results)")
        else:
            print(f"  ⚠ No knowledge articles found. Trying incident-based similar search...")
            # Fallback: search similar incidents
            await _search_similar_incidents(client, query)

        return articles


async def _search_similar_incidents(client: httpx.AsyncClient, query: str):
    """Fallback: Search for similar resolved incidents."""
    print(f"\n  --- Searching similar resolved incidents ---")
    response = await client.get(
        "/api/now/table/incident",
        params={
            "sysparm_query": f"short_descriptionLIKE{query}^state=6^ORstate=7",
            "sysparm_limit": 10,
            "sysparm_display_value": "true",
            "sysparm_fields": "number,short_description,close_notes,close_code,resolved_at,category",
        },
    )
    response.raise_for_status()
    data = response.json()
    incidents = data.get("result", [])

    print(f"  Found {len(incidents)} resolved similar incidents\n")
    for i, inc in enumerate(incidents[:5]):
        print(f"  [{i+1}] {inc.get('number', 'N/A')} — {inc.get('short_description', 'N/A')[:100]}")
        print(f"      Close Code: {inc.get('close_code', 'N/A')}")
        print(f"      Close Notes: {inc.get('close_notes', 'N/A')[:150]}")
        print(f"      Resolved: {inc.get('resolved_at', 'N/A')}")
        print()


# ─── Test 4: List Recent Incidents ────────────────────────────────────────────


async def test_list_incidents(limit: int = 5) -> list:
    """List recent incidents to find valid ticket numbers for testing."""
    print(f"\n{'='*60}")
    print(f"TEST 4: List Recent Incidents (to find valid ticket numbers)")
    print(f"{'='*60}")

    async with _get_client() as client:
        response = await client.get(
            "/api/now/table/incident",
            params={
                "sysparm_limit": limit,
                "sysparm_display_value": "true",
                "sysparm_orderby": "sys_created_on",
                "sysparm_fields": "number,short_description,state,priority,category,opened_at",
            },
        )

        print(f"  Status: {response.status_code}")
        response.raise_for_status()
        data = response.json()
        incidents = data.get("result", [])

        print(f"  Found {len(incidents)} recent incidents\n")
        for i, inc in enumerate(incidents):
            print(f"  [{i+1}] {inc.get('number')} | {inc.get('state')} | P{inc.get('priority', '?')} | {inc.get('short_description', '')[:60]}")

        if incidents:
            print(f"\n  ✓ Use one of these ticket numbers for detailed tests")
        return incidents


# ─── Main ─────────────────────────────────────────────────────────────────────


async def main():
    print(f"ServiceNow Test Client")
    print(f"Instance: {SERVICENOW_INSTANCE_URL}")
    print(f"Username: {SERVICENOW_USERNAME}")
    print(f"Password: {'*' * len(SERVICENOW_PASSWORD) if SERVICENOW_PASSWORD else '(empty!)'}")

    if not SERVICENOW_INSTANCE_URL:
        print("\nERROR: SERVICENOW_INSTANCE_URL not set in .env")
        sys.exit(1)
    if not SERVICENOW_PASSWORD:
        print("\nERROR: SERVICENOW_PASSWORD not set in .env")
        sys.exit(1)

    # Test 4 first: list incidents to find a valid ticket number
    incidents = await test_list_incidents(limit=5)

    # Use first found incident or a default
    test_ticket = "INC0000001"
    if incidents:
        test_ticket = incidents[0].get("number", test_ticket)

    # Test 1: Get specific incident
    incident = await test_get_incident(test_ticket)

    # Test 2: Get comments for that incident
    await test_get_comments(test_ticket)

    # Test 3: Search knowledge base using the incident description
    search_query = "error"
    if incident:
        search_query = incident.get("short_description", "error")[:50]
    await test_search_knowledge_base(search_query)

    print(f"\n{'='*60}")
    print("ALL TESTS COMPLETED")
    print(f"{'='*60}")


if __name__ == "__main__":
    asyncio.run(main())

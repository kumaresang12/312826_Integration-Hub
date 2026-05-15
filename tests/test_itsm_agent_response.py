"""Simulate ITSM Orchestrator Agent A2A response for INC0010001.

Shows the enriched response with KB articles, similar incidents, and problem records.
"""

import asyncio
import json
import os
import sys

import httpx
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

# Add the itsm-orchestrator-agent to path for direct handler testing
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "itsm-orchestrator-agent"))

SERVICENOW_INSTANCE_URL = os.getenv("SERVICENOW_INSTANCE_URL", "").rstrip("/")
SERVICENOW_USERNAME = os.getenv("SERVICENOW_USERNAME", "admin")
SERVICENOW_PASSWORD = os.getenv("SERVICENOW_PASSWORD", "")

TICKET_ID = "INC0010001"


async def main():
    print(f"Simulating ITSM Orchestrator Agent call for: {TICKET_ID}")
    print(f"Instance: {SERVICENOW_INSTANCE_URL}")
    print(f"This shows the FULL A2A response with knowledge context\n")

    # Patch settings for the handler
    os.environ["SERVICENOW_INSTANCE_URL"] = SERVICENOW_INSTANCE_URL
    os.environ["SERVICENOW_USERNAME"] = SERVICENOW_USERNAME
    os.environ["SERVICENOW_PASSWORD"] = SERVICENOW_PASSWORD

    from app.handlers.ticket_retriever import TicketRetriever

    retriever = TicketRetriever()
    result = await retriever.get_incident_with_context(TICKET_ID)

    if result.get("error"):
        print(f"ERROR: {result['error']}")
        return

    # Format text response (same as _format_incident_with_context_response)
    incident = result["incident"]
    kb_articles = result.get("related_kb_articles", [])
    similar_incidents = result.get("similar_incidents", [])
    related_problems = result.get("related_problems", [])
    summary = result["context_summary"]

    # Build A2A response
    text_lines = []
    text_lines.append(f"**{incident.get('number')}** — {incident.get('short_description')}")
    text_lines.append(f"\nState: {incident.get('state')} | Priority: {incident.get('priority')} | Category: {incident.get('category')}")
    text_lines.append(f"\n---\n**Related KB Articles ({len(kb_articles)})**")
    for i, a in enumerate(kb_articles[:5]):
        text_lines.append(f"  [{i+1}] {a.get('number')} — {a.get('short_description','')[:80]}")
    text_lines.append(f"\n**Similar Resolved Incidents ({len(similar_incidents)})**")
    for i, inc in enumerate(similar_incidents[:5]):
        text_lines.append(f"  [{i+1}] {inc.get('number')} — {inc.get('short_description','')[:80]}")
        text_lines.append(f"      Resolution: {(inc.get('close_notes') or 'N/A')[:150]}")
    text_lines.append(f"\n**Related Problems ({len(related_problems)})**")
    for i, p in enumerate(related_problems[:5]):
        text_lines.append(f"  [{i+1}] {p.get('number')} — {p.get('short_description','')[:80]}")
        text_lines.append(f"      Fix: {(p.get('fix_notes') or 'N/A')[:150]}")

    text = "\n".join(text_lines)

    a2a_response = {
        "jsonrpc": "2.0",
        "id": "req-001",
        "result": {
            "status": {"state": "completed", "message": text[:200]},
            "artifacts": [{
                "name": "result",
                "parts": [
                    {"type": "text", "text": text},
                    {"type": "data", "data": result},
                ]
            }]
        }
    }

    print("=" * 70)
    print("A2A RESPONSE — POST /a2a (step_name='retrieve ticket')")
    print("=" * 70)
    print(json.dumps(a2a_response, indent=2, default=str))

    # Summary
    print(f"\n{'=' * 70}")
    print("CONTEXT SUMMARY")
    print("=" * 70)
    print(f"  Incident:              {summary['incident_number']} — {summary['short_description']}")
    print(f"  KB Articles Found:     {summary['kb_articles_found']}")
    print(f"  Similar Incidents:     {summary['similar_incidents_found']}")
    print(f"  Problem Records:       {summary['problems_found']}")
    print(f"\n  This context flows to downstream phases (fix identification, code analysis)")


if __name__ == "__main__":
    asyncio.run(main())

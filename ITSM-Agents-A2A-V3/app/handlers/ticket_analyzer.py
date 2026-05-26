"""Ticket Analyzer handler - searches Enterprise Memory for similar tickets."""

import logging
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class TicketAnalyzer:
    """Analyzes ITSM tickets and finds similar resolutions from Enterprise Memory."""

    def __init__(self):
        self.enterprise_memory_url = settings.enterprise_memory_base_url.rstrip("/")

    async def search_similar_tickets(
        self,
        ticket_description: str,
        ticket_number: str = "",
        category: str = "",
    ) -> dict[str, Any]:
        """Search Enterprise Memory for similar past incidents.

        Args:
            ticket_description: The incident description/summary
            ticket_number: Original ticket number for context
            category: Incident category for filtering

        Returns:
            Structured results with similar tickets and resolution patterns
        """
        logger.info(f"Searching similar tickets for: {ticket_number}")

        # Build search query combining description and category
        search_query = ticket_description
        if category:
            search_query = f"{category}: {search_query}"

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Call Enterprise Memory RAG API
                response = await client.post(
                    f"{self.enterprise_memory_url}/api/v1/search",
                    json={
                        "query": search_query,
                        "classification_context": "itsm_incidents",
                        "similarity_percentage": 60,
                        "chunk_limit": 20,
                        "metadata_filter": {
                            "type": "incident_resolution",
                        },
                    },
                )
                response.raise_for_status()
                data = response.json()

        except httpx.HTTPStatusError as e:
            logger.warning(f"Enterprise Memory returned {e.response.status_code}")
            return self._empty_result(ticket_number, "Enterprise Memory API error")
        except httpx.ConnectError:
            logger.warning("Cannot connect to Enterprise Memory")
            return self._empty_result(ticket_number, "Enterprise Memory unavailable")

        # Parse and structure results
        chunks = data.get("results", data.get("chunks", []))
        if not chunks:
            return self._empty_result(ticket_number, "No similar tickets found")

        similar_tickets = []
        for i, chunk in enumerate(chunks[:10]):
            similar_tickets.append({
                "rank": i + 1,
                "similarity_score": chunk.get("score", chunk.get("similarity", 0)),
                "ticket_id": chunk.get("metadata", {}).get("ticket_id", f"HIST-{i+1}"),
                "summary": chunk.get("content", chunk.get("text", ""))[:500],
                "resolution": chunk.get("metadata", {}).get("resolution", ""),
                "category": chunk.get("metadata", {}).get("category", ""),
                "fix_type": chunk.get("metadata", {}).get("fix_type", ""),
            })

        return {
            "source_ticket": ticket_number,
            "search_query": search_query,
            "total_results": len(similar_tickets),
            "similar_tickets": similar_tickets,
            "resolution_patterns": self._extract_patterns(similar_tickets),
        }

    def _extract_patterns(self, tickets: list[dict]) -> list[str]:
        """Extract common resolution patterns from similar tickets."""
        patterns = []
        fix_types = set()
        for ticket in tickets:
            if ticket.get("fix_type"):
                fix_types.add(ticket["fix_type"])
            if ticket.get("resolution"):
                patterns.append(ticket["resolution"][:200])

        return {
            "fix_types": list(fix_types),
            "resolution_summaries": patterns[:5],
        }

    def _empty_result(self, ticket_number: str, reason: str) -> dict[str, Any]:
        """Return empty result structure."""
        return {
            "source_ticket": ticket_number,
            "total_results": 0,
            "similar_tickets": [],
            "resolution_patterns": {"fix_types": [], "resolution_summaries": []},
            "note": reason,
        }

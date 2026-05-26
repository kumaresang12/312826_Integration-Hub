"""Ticket Retriever handler - ServiceNow API fallback when LiteLLM MCP is unavailable.

Directly calls ServiceNow Table API to retrieve incident details, work notes,
and perform updates. This is used by the orchestrator agent as a fallback
pattern when the MCP-based ServiceNow tools are not reachable via LiteLLM.
"""

import logging
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class TicketRetriever:
    """Direct ServiceNow API client for incident retrieval and management."""

    def __init__(self):
        self.base_url = settings.servicenow_instance_url.rstrip("/")
        self.auth = (settings.servicenow_username, settings.servicenow_password)
        self.headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-no-response-body": "false",
        }

    def _get_client(self) -> httpx.AsyncClient:
        """Create an async HTTP client with ServiceNow auth."""
        return httpx.AsyncClient(
            base_url=self.base_url,
            auth=self.auth,
            headers=self.headers,
            timeout=30.0,
        )

    async def get_incident(self, incident_number: str) -> dict[str, Any]:
        """Fetch full incident details by incident number.

        Args:
            incident_number: ServiceNow incident number (e.g., INC0012345)

        Returns:
            Incident record or error dict
        """
        logger.info(f"Retrieving incident: {incident_number}")
        async with self._get_client() as client:
            response = await client.get(
                "/api/now/table/incident",
                params={
                    "sysparm_query": f"number={incident_number}",
                    "sysparm_limit": 1,
                    "sysparm_display_value": "true",
                },
            )
            response.raise_for_status()
            data = response.json()
            results = data.get("result", [])
            if not results:
                return {"error": f"Incident {incident_number} not found"}
            return results[0]

    async def get_incident_with_context(self, incident_number: str) -> dict[str, Any]:
        """Fetch incident details enriched with KB articles, similar tickets, and problem records.

        This provides full context for downstream fix phases.

        Args:
            incident_number: ServiceNow incident number

        Returns:
            Dict with incident, related_kb_articles, similar_incidents, related_problems
        """
        logger.info(f"Retrieving incident with full context: {incident_number}")

        incident = await self.get_incident(incident_number)
        if incident.get("error"):
            return incident

        short_desc = incident.get("short_description", "")
        category = incident.get("category", "")

        # Extract search keywords from short_description
        keywords = self._extract_keywords(short_desc)
        logger.info(
            f"[ContextSearch] short_desc='{short_desc}' → keywords={keywords}"
        )

        # Fetch related knowledge sources in parallel
        import asyncio
        kb_task = self._search_kb_articles(short_desc, keywords)
        similar_task = self._search_similar_incidents(short_desc, keywords, incident_number)
        problems_task = self._search_related_problems(short_desc, keywords)

        kb_articles, similar_incidents, related_problems = await asyncio.gather(
            kb_task, similar_task, problems_task
        )

        return {
            "incident": incident,
            "related_kb_articles": kb_articles,
            "similar_incidents": similar_incidents,
            "related_problems": related_problems,
            "context_summary": {
                "incident_number": incident_number,
                "short_description": short_desc,
                "category": category,
                "priority": incident.get("priority", ""),
                "kb_articles_found": len(kb_articles),
                "similar_incidents_found": len(similar_incidents),
                "problems_found": len(related_problems),
            },
        }

    def _extract_keywords(self, text: str) -> list[str]:
        """Extract meaningful keywords from text for ServiceNow queries.

        Filters out generic IT/ITSM filler words that match too broadly
        and preserves domain-specific terms that indicate the actual issue.
        """
        stop_words = {"the", "a", "an", "is", "are", "was", "were", "be", "been",
                      "to", "of", "in", "for", "on", "with", "at", "by", "from",
                      "and", "or", "not", "it", "this", "that", "but", "do", "does",
                      "has", "have", "had", "will", "can", "my", "our", "i", "we",
                      "need", "new", "set", "get", "use", "using"}
        # Generic ITSM terms that appear in many tickets but aren't discriminating
        generic_itsm = {"issue", "issues", "error", "errors", "problem", "problems",
                        "incident", "request", "ticket", "help", "support",
                        "unable", "cannot", "failing", "failed", "failure",
                        "application", "system", "service", "server", "user"}
        words = text.lower().split()
        keywords = [
            w for w in words
            if len(w) > 2 and w.isalpha()
            and w not in stop_words
            and w not in generic_itsm
        ]
        # If all words were filtered as generic, fall back to less aggressive filter
        if not keywords:
            keywords = [
                w for w in words
                if len(w) > 3 and w.isalpha() and w not in stop_words
            ]
        return keywords[:5]

    async def _search_kb_articles(self, description: str, keywords: list[str]) -> list[dict[str, Any]]:
        """Search ServiceNow Knowledge Base for related articles."""
        try:
            # Build query: ALL keywords must appear (AND logic) in either
            # short_description or text. This prevents broad OR matches
            # returning irrelevant articles.
            #
            # ServiceNow encoded query AND logic:
            # (short_descriptionLIKEkw1 OR textLIKEkw1) AND
            # (short_descriptionLIKEkw2 OR textLIKEkw2) AND ...
            #
            # In ServiceNow query syntax: ^NQ is OR between groups,
            # ^ is AND within a group. We need a different approach:
            # Use textLIKE with AND (^) to require ALL keywords in the text.
            kw_list = keywords[:4] if keywords else []
            if not kw_list:
                return []

            # Strategy: require all keywords in text field (most content is there)
            # Fall back to OR on short_description if AND is too strict
            and_parts = [f"textLIKE{kw}" for kw in kw_list]
            and_query = "^".join(and_parts)
            full_query = f"{and_query}^workflow_state=published"

            async with self._get_client() as client:
                response = await client.get(
                    "/api/now/table/kb_knowledge",
                    params={
                        "sysparm_query": full_query,
                        "sysparm_limit": 5,
                        "sysparm_display_value": "true",
                        "sysparm_fields": "number,short_description,text,category,author,sys_created_on",
                    },
                )
                response.raise_for_status()
                articles = response.json().get("result", [])

                # If AND was too strict and returned nothing, try with fewer keywords
                if not articles and len(kw_list) > 1:
                    # Try with just the top 2 most specific keywords
                    and_parts = [f"textLIKE{kw}" for kw in kw_list[:2]]
                    and_query = "^".join(and_parts)
                    full_query = f"{and_query}^workflow_state=published"
                    response = await client.get(
                        "/api/now/table/kb_knowledge",
                        params={
                            "sysparm_query": full_query,
                            "sysparm_limit": 5,
                            "sysparm_display_value": "true",
                            "sysparm_fields": "number,short_description,text,category,author,sys_created_on",
                        },
                    )
                    response.raise_for_status()
                    articles = response.json().get("result", [])

                # Clean up text (strip HTML tags and truncate for context passing)
                for article in articles:
                    if article.get("text"):
                        import re
                        clean = re.sub(r"<[^>]+>", " ", article["text"])
                        clean = re.sub(r"\s+", " ", clean).strip()
                        article["text"] = clean[:500]

                logger.info(f"KB search found {len(articles)} articles for keywords: {kw_list}")
                return articles

        except Exception as e:
            logger.warning(f"KB article search failed: {e}")
            return []

    async def _search_similar_incidents(
        self, description: str, keywords: list[str], exclude_number: str = ""
    ) -> list[dict[str, Any]]:
        """Search for similar resolved/closed incidents."""
        try:
            # Build query: require ALL keywords in short_description (AND logic)
            # This prevents matching tickets that share just one generic word
            kw_list = keywords[:4] if keywords else []
            if not kw_list:
                return []

            and_parts = [f"short_descriptionLIKE{kw}" for kw in kw_list]
            kw_query = "^".join(and_parts)
            # Only resolved (6) or closed (7) incidents, exclude self
            full_query = f"{kw_query}^stateIN6,7"
            if exclude_number:
                full_query += f"^number!={exclude_number}"

            async with self._get_client() as client:
                response = await client.get(
                    "/api/now/table/incident",
                    params={
                        "sysparm_query": full_query,
                        "sysparm_limit": 5,
                        "sysparm_display_value": "true",
                        "sysparm_fields": "number,short_description,close_notes,close_code,resolved_at,category,priority,description",
                    },
                )
                response.raise_for_status()
                incidents = response.json().get("result", [])

                # If AND was too strict, relax to top 2 keywords
                if not incidents and len(kw_list) > 2:
                    and_parts = [f"short_descriptionLIKE{kw}" for kw in kw_list[:2]]
                    kw_query = "^".join(and_parts)
                    full_query = f"{kw_query}^stateIN6,7"
                    if exclude_number:
                        full_query += f"^number!={exclude_number}"
                    response = await client.get(
                        "/api/now/table/incident",
                        params={
                            "sysparm_query": full_query,
                            "sysparm_limit": 5,
                            "sysparm_display_value": "true",
                            "sysparm_fields": "number,short_description,close_notes,close_code,resolved_at,category,priority,description",
                        },
                    )
                    response.raise_for_status()
                    incidents = response.json().get("result", [])

                # Last fallback: single most-specific keyword
                if not incidents and kw_list:
                    full_query = f"short_descriptionLIKE{kw_list[0]}^stateIN6,7"
                    if exclude_number:
                        full_query += f"^number!={exclude_number}"
                    response = await client.get(
                        "/api/now/table/incident",
                        params={
                            "sysparm_query": full_query,
                            "sysparm_limit": 5,
                            "sysparm_display_value": "true",
                            "sysparm_fields": "number,short_description,close_notes,close_code,resolved_at,category,priority,description",
                        },
                    )
                    response.raise_for_status()
                    incidents = response.json().get("result", [])

                # Strip HTML and truncate for context passing
                import re
                for inc in incidents:
                    if inc.get("description"):
                        clean = re.sub(r"<[^>]+>", " ", inc["description"])
                        inc["description"] = re.sub(r"\s+", " ", clean).strip()[:300]
                    if inc.get("close_notes"):
                        clean = re.sub(r"<[^>]+>", " ", inc["close_notes"])
                        inc["close_notes"] = re.sub(r"\s+", " ", clean).strip()[:300]

                logger.info(f"Similar incident search found {len(incidents)} results for keywords: {kw_list}")
                return incidents

        except Exception as e:
            logger.warning(f"Similar incident search failed: {e}")
            return []

    async def _search_related_problems(self, description: str, keywords: list[str]) -> list[dict[str, Any]]:
        """Search for related Problem records and Known Errors."""
        try:
            kw_list = keywords[:4] if keywords else []
            if not kw_list:
                return []

            # Use AND logic: require all keywords in short_description
            and_parts = [f"short_descriptionLIKE{kw}" for kw in kw_list]
            kw_query = "^".join(and_parts)

            async with self._get_client() as client:
                response = await client.get(
                    "/api/now/table/problem",
                    params={
                        "sysparm_query": kw_query,
                        "sysparm_limit": 5,
                        "sysparm_display_value": "true",
                        "sysparm_fields": "number,short_description,known_error,fix_notes,workaround,state,priority,cause_notes",
                    },
                )
                response.raise_for_status()
                problems = response.json().get("result", [])

                # If AND too strict, relax to top 2 keywords
                if not problems and len(kw_list) > 2:
                    and_parts = [f"short_descriptionLIKE{kw}" for kw in kw_list[:2]]
                    kw_query = "^".join(and_parts)
                    response = await client.get(
                        "/api/now/table/problem",
                        params={
                            "sysparm_query": kw_query,
                            "sysparm_limit": 5,
                            "sysparm_display_value": "true",
                            "sysparm_fields": "number,short_description,known_error,fix_notes,workaround,state,priority,cause_notes",
                        },
                    )
                    response.raise_for_status()
                    problems = response.json().get("result", [])

                # Last fallback: single most specific keyword
                if not problems and kw_list:
                    response = await client.get(
                        "/api/now/table/problem",
                        params={
                            "sysparm_query": f"short_descriptionLIKE{kw_list[0]}",
                            "sysparm_limit": 5,
                            "sysparm_display_value": "true",
                            "sysparm_fields": "number,short_description,known_error,fix_notes,workaround,state,priority,cause_notes",
                        },
                    )
                    response.raise_for_status()
                    problems = response.json().get("result", [])

                # Strip HTML and clean nulls for serialization
                import re
                for p in problems:
                    for key in ["workaround", "fix_notes", "cause_notes"]:
                        if p.get(key) is None:
                            p[key] = ""
                        elif p.get(key):
                            clean = re.sub(r"<[^>]+>", " ", p[key])
                            p[key] = re.sub(r"\s+", " ", clean).strip()[:300]

                logger.info(f"Problem search found {len(problems)} results for keywords: {kw_list}")
                return problems

        except Exception as e:
            logger.warning(f"Problem record search failed: {e}")
            return []

    async def get_comments(self, incident_number: str) -> dict[str, Any]:
        """Fetch work notes and comments for an incident.

        Args:
            incident_number: ServiceNow incident number

        Returns:
            Dict with incident_number and list of journal entries
        """
        logger.info(f"Retrieving comments for: {incident_number}")
        async with self._get_client() as client:
            # Get sys_id from incident number
            inc_response = await client.get(
                "/api/now/table/incident",
                params={
                    "sysparm_query": f"number={incident_number}",
                    "sysparm_limit": 1,
                    "sysparm_fields": "sys_id",
                },
            )
            inc_response.raise_for_status()
            inc_data = inc_response.json()
            results = inc_data.get("result", [])
            if not results:
                return {"error": f"Incident {incident_number} not found", "comments": []}

            sys_id = results[0]["sys_id"]

            # Fetch journal entries (work notes + comments)
            journal_response = await client.get(
                "/api/now/table/sys_journal_field",
                params={
                    "sysparm_query": f"element_id={sys_id}^ORDERBYDESCsys_created_on",
                    "sysparm_limit": 50,
                    "sysparm_display_value": "true",
                },
            )
            journal_response.raise_for_status()
            journal_data = journal_response.json()
            entries = journal_data.get("result", [])

            # Strip HTML from journal entry values
            import re
            for entry in entries:
                if entry.get("value"):
                    clean = re.sub(r"<[^>]+>", " ", entry["value"])
                    entry["value"] = re.sub(r"\s+", " ", clean).strip()

            return {
                "incident_number": incident_number,
                "total_entries": len(entries),
                "comments": entries,
            }

    async def list_incidents(
        self, query: str = "", limit: int = 10
    ) -> dict[str, Any]:
        """List incidents with optional encoded query filter.

        Args:
            query: ServiceNow encoded query (e.g., 'priority=1^state=2')
            limit: Max results (capped at 100)

        Returns:
            Dict with count and incident list
        """
        logger.info(f"Listing incidents: query='{query}', limit={limit}")
        async with self._get_client() as client:
            params: dict[str, Any] = {
                "sysparm_limit": min(limit, 100),
                "sysparm_display_value": "true",
                "sysparm_orderby": "sys_created_on",
            }
            if query:
                params["sysparm_query"] = query

            response = await client.get("/api/now/table/incident", params=params)
            response.raise_for_status()
            data = response.json()
            results = data.get("result", [])

            return {
                "count": len(results),
                "incidents": results,
            }

    async def search_incidents(
        self, criteria: dict[str, Any] | None = None, limit: int = 20
    ) -> dict[str, Any]:
        """Search incidents using dynamic criteria.

        Builds a ServiceNow encoded query from human-friendly criteria keys.
        Supports flexible lookup by assigned_to, assignment_group, priority,
        state, category, subcategory, opened_by, caller, severity, impact,
        urgency, short_description keywords, and date ranges.

        Args:
            criteria: Dict of search criteria. Supported keys:
                - assigned_to: Username or display name of assignee
                - assignment_group: Assignment group name
                - opened_by: Username or display name of opener
                - caller: Caller display name
                - priority: Priority value (1=Critical, 2=High, 3=Moderate, 4=Low)
                - state: State value or name (1=New, 2=In Progress, 3=On Hold,
                         6=Resolved, 7=Closed) or comma-separated for multiple
                - impact: Impact value (1=High, 2=Medium, 3=Low)
                - urgency: Urgency value (1=High, 2=Medium, 3=Low)
                - category: Category name
                - subcategory: Subcategory name
                - keywords: Space-separated keywords to match in short_description
                - created_after: ISO date string (e.g. '2025-01-01')
                - created_before: ISO date string
                - active: If True, exclude resolved/closed (state NOT IN 6,7)
            limit: Max results (capped at 100)

        Returns:
            Dict with count, criteria_used, and incidents list
        """
        criteria = criteria or {}
        query_parts: list[str] = []

        # ── Field-based filters ──────────────────────────────────────────
        # ServiceNow display-value queries use LIKE for name fields and
        # exact match (=) for coded values (priority, state).
        _field_map: list[tuple[list[str], str, str]] = [
            # (criteria keys, SN field, match type: 'like' | 'eq' | 'in')
            # Reference fields MUST use dot-walking (e.g. assigned_to.name)
            # because the raw field stores a sys_id, not a display value.
            (["assigned_to", "assignee", "user", "username"], "assigned_to.name", "like"),
            (["assignment_group", "group", "team"], "assignment_group.name", "like"),
            (["opened_by", "opener", "created_by"], "opened_by.name", "like"),
            (["caller", "caller_id"], "caller_id.name", "like"),
            (["category", "cat"], "category", "like"),
            (["subcategory", "subcat", "sub_category"], "subcategory", "like"),
            (["priority", "pri"], "priority", "eq"),
            (["impact"], "impact", "eq"),
            (["urgency"], "urgency", "eq"),
        ]

        for aliases, sn_field, match_type in _field_map:
            for alias in aliases:
                value = criteria.get(alias)
                if value is not None:
                    value = str(value).strip()
                    if not value:
                        continue
                    if match_type == "like":
                        query_parts.append(f"{sn_field}LIKE{value}")
                    elif match_type == "eq":
                        query_parts.append(f"{sn_field}={value}")
                    break  # first matching alias wins

        # State filter (supports single value, comma-separated, or name mapping)
        state_val = criteria.get("state") or criteria.get("status")
        if state_val is not None:
            state_str = str(state_val).strip().lower()
            _state_name_map = {
                "new": "1", "open": "1",
                "in progress": "2", "in_progress": "2", "active": "2",
                "on hold": "3", "on_hold": "3", "pending": "3",
                "resolved": "6",
                "closed": "7",
            }
            if state_str in _state_name_map:
                query_parts.append(f"state={_state_name_map[state_str]}")
            elif "," in state_str:
                # Multiple states: "1,2" or "new,in progress"
                mapped = []
                for s in state_str.split(","):
                    s = s.strip()
                    mapped.append(_state_name_map.get(s, s))
                query_parts.append(f"stateIN{','.join(mapped)}")
            else:
                query_parts.append(f"state={state_str}")

        # Active filter — exclude resolved/closed
        if criteria.get("active"):
            query_parts.append("stateNOT IN6,7")

        # Keyword search in short_description
        keywords = criteria.get("keywords") or criteria.get("search") or criteria.get("query")
        if keywords:
            for kw in str(keywords).split()[:5]:
                kw = kw.strip()
                if len(kw) > 2:
                    query_parts.append(f"short_descriptionLIKE{kw}")

        # Date range filters
        created_after = criteria.get("created_after") or criteria.get("since")
        if created_after:
            query_parts.append(f"sys_created_on>={created_after}")

        created_before = criteria.get("created_before") or criteria.get("before")
        if created_before:
            query_parts.append(f"sys_created_on<={created_before}")

        # Order by priority (most critical first), then creation date
        order = "ORDERBYpriority^ORDERBYDESCsys_created_on"

        encoded_query = "^".join(query_parts) if query_parts else ""
        if encoded_query:
            encoded_query += f"^{order}"
        else:
            encoded_query = order

        logger.info(
            "Searching incidents: criteria=%s → encoded_query='%s', limit=%d",
            criteria, encoded_query, limit,
        )

        async with self._get_client() as client:
            response = await client.get(
                "/api/now/table/incident",
                params={
                    "sysparm_query": encoded_query,
                    "sysparm_limit": min(limit, 100),
                    "sysparm_display_value": "true",
                    "sysparm_fields": (
                        "number,short_description,priority,state,assigned_to,"
                        "assignment_group,category,subcategory,opened_by,"
                        "caller_id,impact,urgency,sys_created_on,sys_updated_on,"
                        "opened_at,description"
                    ),
                },
            )
            response.raise_for_status()
            data = response.json()
            results = data.get("result", [])

            # Truncate description for payload size and normalize
            # reference fields (ServiceNow returns dicts with display_value/link)
            for inc in results:
                if inc.get("description"):
                    import re as _re
                    clean = _re.sub(r"<[^>]+>", " ", inc["description"])
                    inc["description"] = _re.sub(r"\s+", " ", clean).strip()[:300]
                # Flatten reference fields to plain display values
                for key in list(inc.keys()):
                    val = inc[key]
                    if isinstance(val, dict) and "display_value" in val:
                        inc[key] = val["display_value"] or ""

            logger.info(
                "Incident search returned %d results for criteria: %s",
                len(results), criteria,
            )

            return {
                "count": len(results),
                "criteria_used": criteria,
                "encoded_query": encoded_query,
                "incidents": results,
            }

    async def update_incident(
        self,
        incident_number: str,
        state: str | None = None,
        work_notes: str | None = None,
        close_notes: str | None = None,
        close_code: str | None = None,
    ) -> dict[str, Any]:
        """Update an incident (state, work notes, close notes)."""
        logger.info(f"Updating incident: {incident_number}")

        # Resolve sys_id
        async with self._get_client() as client:
            inc_response = await client.get(
                "/api/now/table/incident",
                params={
                    "sysparm_query": f"number={incident_number}",
                    "sysparm_limit": 1,
                    "sysparm_fields": "sys_id",
                },
            )
            inc_response.raise_for_status()
            inc_data = inc_response.json()
            results = inc_data.get("result", [])
            if not results:
                return {"error": f"Incident {incident_number} not found"}
            sys_id = results[0]["sys_id"]

        # Build update payload — all fields in a single PATCH
        # ServiceNow requires close_code + close_notes in the SAME request
        # as the state transition (data policy validates at transition time).
        update_data: dict[str, Any] = {}
        if state:
            update_data["state"] = state
        if work_notes:
            update_data["work_notes"] = work_notes
        if close_notes:
            update_data["close_notes"] = close_notes
        if close_code:
            update_data["close_code"] = close_code

        if not update_data:
            return {"error": "No update fields provided"}

        # Use a fresh client (separate from GET) to avoid CSRF cookie issues
        async with self._get_client() as patch_client:
            response = await patch_client.patch(
                f"/api/now/table/incident/{sys_id}",
                json=update_data,
            )
            if response.status_code != 200:
                error_detail = ""
                try:
                    error_detail = response.json().get("error", {}).get("detail", response.text[:300])
                except Exception:
                    error_detail = response.text[:300]
                logger.error(
                    "PATCH returned %d for %s: %s", response.status_code, incident_number, error_detail
                )
                return {"error": f"ServiceNow returned {response.status_code}: {error_detail}"}
            data = response.json()
            logger.info("Successfully updated %s", incident_number)
            return data.get("result", {})

    async def handle_request(
        self,
        action: str,
        incident_number: str = "",
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Route a ticket retriever request to the appropriate method.

        Args:
            action: One of 'get_incident', 'get_comments', 'list_incidents',
                    'search_incidents', 'update_incident'
            incident_number: Incident number (required for most actions)
            **kwargs: Additional params passed to the action method

        Returns:
            Action result dict
        """
        try:
            if action == "get_incident":
                if not incident_number:
                    return {"error": "incident_number is required"}
                return await self.get_incident(incident_number)

            elif action == "get_comments":
                if not incident_number:
                    return {"error": "incident_number is required"}
                return await self.get_comments(incident_number)

            elif action == "list_incidents":
                return await self.list_incidents(
                    query=kwargs.get("query", ""),
                    limit=kwargs.get("limit", 10),
                )

            elif action == "search_incidents":
                return await self.search_incidents(
                    criteria=kwargs.get("criteria", {}),
                    limit=kwargs.get("limit", 20),
                )

            elif action == "update_incident":
                if not incident_number:
                    return {"error": "incident_number is required"}
                return await self.update_incident(
                    incident_number=incident_number,
                    state=kwargs.get("state"),
                    work_notes=kwargs.get("work_notes"),
                    close_notes=kwargs.get("close_notes"),
                    close_code=kwargs.get("close_code"),
                )

            else:
                return {"error": f"Unknown action: {action}. Supported: get_incident, get_comments, list_incidents, search_incidents, update_incident"}

        except httpx.HTTPStatusError as e:
            logger.error(f"ServiceNow API error: {e.response.status_code} - {e.response.text[:200]}")
            return {"error": f"ServiceNow API returned {e.response.status_code}"}
        except httpx.ConnectError:
            logger.error("Cannot connect to ServiceNow instance")
            return {"error": "ServiceNow instance unreachable"}
        except Exception as e:
            logger.error(f"Ticket retriever error: {e}", exc_info=True)
            return {"error": str(e)}

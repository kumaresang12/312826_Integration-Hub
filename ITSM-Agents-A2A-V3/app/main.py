"""ITSM A2A Orchestrator Agent - Main application.

Implements A2A protocol (JSON-RPC 2.0) with message routing based on step context
from the Integration Hub execution service.
"""

import asyncio
import json
import logging
import re
from typing import Any

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.agent_card import AGENT_CARD
from app.config import settings
from app.handlers.code_analyzer import CodeAnalyzer
from app.handlers.code_fixer import CodeFixer
from app.handlers.fix_planner import FixPlanner
from app.handlers.ticket_analyzer import TicketAnalyzer
from app.handlers.ticket_retriever import TicketRetriever
from app.models.responses import (
    A2AArtifact,
    A2AArtifactPart,
    A2AResponse,
    A2ATaskResult,
    A2ATaskStatus,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="ITSM A2A Orchestrator Agent",
    description="A2A orchestrator agent for ITSM incident resolution",
    version="1.0.0",
)

# Initialize handlers
ticket_retriever = TicketRetriever()
ticket_analyzer = TicketAnalyzer()
code_analyzer = CodeAnalyzer()
fix_planner = FixPlanner()
code_fixer = CodeFixer()


@app.on_event("startup")
async def startup_event():
    """Raise Starlette's sync-endpoint threadpool for concurrent blocking calls."""
    from anyio import to_thread
    to_thread.current_default_thread_limiter().total_tokens = settings.anyio_threads
    logger.info(f"Thread limiter set to {settings.anyio_threads} tokens")


# ─── A2A Protocol Endpoints ──────────────────────────────────────────────────


@app.get("/.well-known/agent.json")
async def agent_card():
    """A2A Agent Card discovery endpoint."""
    return AGENT_CARD


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "itsm-orchestrator-agent"}


async def _handle_a2a_request(request: Request) -> JSONResponse:
    """Shared handler for A2A JSON-RPC 2.0 requests."""
    body = await request.json()

    jsonrpc_id = body.get("id")
    method = body.get("method", "message/send")
    params = body.get("params", {})

    if method != "message/send":
        return JSONResponse(content={
            "jsonrpc": "2.0",
            "id": jsonrpc_id,
            "error": {"code": -32601, "message": f"Method not supported: {method}"},
        })

    try:
        result = await _route_message(params)
        return JSONResponse(content={
            "jsonrpc": "2.0",
            "id": jsonrpc_id,
            "result": result,
        })
    except Exception as e:
        logger.error(f"A2A message handling failed: {e}", exc_info=True)
        return JSONResponse(content={
            "jsonrpc": "2.0",
            "id": jsonrpc_id,
            "error": {"code": -32000, "message": str(e)},
        })


@app.post("/a2a")
async def a2a_endpoint(request: Request):
    """A2A JSON-RPC 2.0 message handler (canonical path)."""
    return await _handle_a2a_request(request)


@app.post("/")
async def a2a_root_endpoint(request: Request):
    """A2A JSON-RPC 2.0 message handler at root.

    The Integration Hub execution service POSTs to the agent base URL
    root (per A2A spec convention used by the platform's A2ACaller).
    """
    return await _handle_a2a_request(request)


@app.post("/api/tickets/search")
async def search_tickets_endpoint(request: Request):
    """Direct REST endpoint for searching ServiceNow tickets.

    Used by the Integration Hub's conversation builder service for
    interactive ticket browsing flows. Accepts search criteria as JSON
    and returns matching incidents.

    Request body:
        {
            "criteria": {
                "assigned_to": "john.doe",
                "priority": "1",
                "state": "new,in progress",
                "active": true,
                ...
            },
            "limit": 20
        }

    Response:
        {
            "count": N,
            "criteria_used": {...},
            "encoded_query": "...",
            "incidents": [...]
        }
    """
    try:
        body = await request.json()
        criteria = body.get("criteria", {})
        limit = body.get("limit", 20)

        result = await ticket_retriever.search_incidents(
            criteria=criteria,
            limit=limit,
        )
        return JSONResponse(content=result)
    except Exception as e:
        logger.error(f"Ticket search failed: {e}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"error": str(e), "count": 0, "incidents": []},
        )


@app.get("/api/tickets/{incident_number}")
async def get_ticket_endpoint(incident_number: str):
    """Direct REST endpoint for fetching a single incident's details.

    Used by the Integration Hub's conversation builder service for
    ticket status inquiries.

    Response:
        Full incident record with display values, or error dict.
    """
    try:
        result = await ticket_retriever.get_incident(incident_number)
        if result.get("error"):
            return JSONResponse(status_code=404, content=result)
        # Flatten reference fields for display
        for key, val in list(result.items()):
            if isinstance(val, dict) and "display_value" in val:
                result[key] = val["display_value"]
        return JSONResponse(content=result)
    except Exception as e:
        logger.error(f"Ticket fetch failed: {e}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"error": str(e)},
        )


# ─── Message Router ───────────────────────────────────────────────────────────


async def _route_message(params: dict[str, Any]) -> dict[str, Any]:
    """Route A2A message to the appropriate handler based on step context.

    The Integration Hub execution service follows the standard A2A
    pattern documented for ``apigen-011`` and ``brdanalyzer-012``:

    - The agent's ``input_schema`` declares an ``input`` (string) field,
      which the executor populates with the synthesised step prompt
      built by ``_build_task_prompt``. That prompt begins with
      ``"You are executing Step N: <step_name>"`` and includes the
      step description plus a ``"--- Upstream Step Output ---"`` JSON
      block carrying upstream ``output_data`` (Strategy 2 prompt
      enrichment in ``activity._call_agent_via_a2a``).

    - Any upstream ``output_data`` keys that match a downstream
      ``input_schema`` field name are also auto-injected as data-part
      fields (Strategy 1 direct field match).

    The orchestrator agent therefore needs to:

    1. Parse the ``input`` text to recover the step name and description
       (no JSON-RPC ``metadata`` is sent by the executor).
    2. Parse the ``--- Upstream Step Output ---`` JSON block to recover
       previous step results (ticket data, repo info, fix plan, etc.).
    """
    message = params.get("message", {})

    # Pull the synthesised prompt out of the data part (where IH puts the
    # `input` field) or directly from a text part for compatibility.
    user_text = _extract_text(message)

    # Recover step name + description from the prompt
    step_name, step_description = _parse_prompt_for_step_context(user_text)
    step_name = (step_name or "").lower()

    # Recover upstream step results from the embedded JSON block
    upstream_data = _extract_upstream_output_data(user_text)
    previous_results = _normalise_previous_results(
        [{"step_id": "previous_step", "status": "success",
          "output": "", "output_data": upstream_data}]
        if upstream_data else []
    )

    # Pull any direct-injected fields from the data part(s) — these are
    # input_schema fields the executor auto-merged from upstream output_data.
    direct_fields: dict[str, Any] = {}
    for part in message.get("parts", []) or []:
        if (part.get("kind") or part.get("type")) == "data":
            d = part.get("data") or {}
            for k, v in d.items():
                if k in ("input", "prompt", "query", "text", "message",
                         "session_id", "reset_session"):
                    continue
                direct_fields[k] = v

    # Treat direct-injected fields as the per-step "context" the
    # handlers consume (incident_number, repo_url, etc.).
    context = direct_fields

    # ── Fallback: infer intent from plain A2A text ──
    # When no IH-format step name is found (i.e. the message came from a
    # standard A2A client sending plain text), classify the raw user text
    # into one of the known step names so the existing routing chain works.
    if not step_name:
        step_name = _infer_intent_from_plain_text(user_text)

    logger.info(
        "[A2A_ROUTE] step_name=%r prev_keys=%s context_keys=%s upstream_keys=%s",
        step_name,
        list(previous_results.keys()),
        list(context.keys()),
        list(upstream_data.keys()),
    )

    # Route based on step name/context. Match the canonical step names from
    # skills/itsm_engineering.md AND a wide set of synonyms so calls work
    # whether the executor sends the step name verbatim or a paraphrase.

    # ── Merged Step 1 (NEW taxonomy): Collect Ticket Details & History ──
    # IMPORTANT: this branch MUST come BEFORE the standalone
    # "collect ticket" and "fetch ticket history" branches, otherwise
    # substring match on "collect ticket" would short-circuit the call
    # to the incident-only handler and the history half would never run.
    if (
        ("collect ticket" in step_name or "ticket details" in step_name or "ticket discovery" in step_name)
        and ("history" in step_name or "comments" in step_name or "work notes" in step_name)
    ):
        return await _handle_collect_ticket_and_history(
            user_text, previous_results, context
        )

    elif any(k in step_name for k in (
        "collect ticket", "ticket details", "retrieve ticket",
        "get incident", "lookup itsm", "ticket retriev",
    )):
        return await _handle_ticket_retrieval(user_text, previous_results, context)

    elif any(k in step_name for k in (
        "search ticket", "search incident", "list ticket", "list incident",
        "show ticket", "show incident", "my ticket", "assigned ticket",
        "find ticket", "find incident", "browse ticket", "lookup ticket",
    )):
        return await _handle_search_tickets(user_text, previous_results, context)

    elif any(k in step_name for k in (
        "fetch ticket history", "ticket history", "get comments",
        "work notes", "ticket comments",
    )):
        return await _handle_get_comments(user_text, previous_results, context)

    elif any(k in step_name for k in (
        "search enterprise", "enterprise knowledge", "similar ticket",
    )):
        return await _handle_search_similar_tickets(user_text, previous_results, context)

    elif any(k in step_name for k in (
        "collect github", "github repository", "repository setup",
    )):
        return await _handle_collect_github_url(user_text, context)

    elif any(k in step_name for k in (
        "identify fix", "fix pattern",
    )):
        return await _handle_identify_fix_patterns(user_text, previous_results, context)

    # ── Merged step (NEW taxonomy from skills/itsm_engineering.md): ──
    # "Analyze Repository & Generate Fix Plan" runs the code analysis AND
    # the fix-plan generation back-to-back in a single A2A round-trip,
    # returning a combined output dict so the downstream Confirm Fix
    # Execution / Implement Fix / Resolve Ticket steps see both
    # `repository`/`file_tree`/`relevant_files` AND
    # `plan`/`structured_plan`/`files_to_modify` in their upstream data.
    #
    # IMPORTANT: this branch MUST be evaluated BEFORE the standalone
    # `analyze repository` branch below — substring match would otherwise
    # short-circuit on "analyze repository" alone and the fix-plan half
    # would never run (which surfaces downstream as
    # `[ConfirmFix] structured_plan keys=EMPTY, files_to_modify=0`).
    elif (
        ("analyze repository" in step_name or "analyse repository" in step_name)
        and ("fix plan" in step_name or "generate fix plan" in step_name)
    ):
        return await _handle_analyze_and_generate_fix_plan(
            user_text, previous_results, context
        )

    elif any(k in step_name for k in (
        "analyze repository", "analyse repository", "repository code",
        "code analysis",
    )):
        return await _handle_analyze_code(user_text, previous_results, context)

    elif any(k in step_name for k in (
        "generate fix plan", "fix plan",
    )):
        return await _handle_generate_fix_plan(user_text, previous_results, context)

    elif any(k in step_name for k in (
        "confirm fix", "approval",
    )):
        return await _handle_confirm_fix(user_text, previous_results, context)

    elif any(k in step_name for k in (
        # NEW taxonomy from skills/itsm_engineering.md renamed
        # "Apply Code Fix" → "Implement Fix"; keep both aliases so the
        # orchestrator stays compatible with planner versions that emit
        # either name.
        "apply code fix", "apply fix", "implement fix", "implement code fix",
    )):
        return await _handle_apply_fix(user_text, previous_results, context)

    elif any(k in step_name for k in (
        "confirm resolve", "confirm closure", "confirm ticket",
    )):
        return await _handle_confirm_resolve(user_text, previous_results, context)

    elif any(k in step_name for k in (
        "update servicenow", "update ticket", "close ticket", "resolve ticket",
    )):
        return await _handle_update_ticket(user_text, previous_results, context)

    # ── Step 7 (NEW taxonomy): Summarize Resolution ──
    # Deterministic closure report compiled from all prior step outputs.
    # Placed late in the chain so generic "summary" substrings inside
    # other step names (none in the current taxonomy, but defensive)
    # never short-circuit ahead of more-specific matches.
    elif any(k in step_name for k in (
        "summarize resolution", "summarise resolution",
        "resolution summary", "final summary", "closure report",
        "summarize", "summarise", "summary",
    )):
        return await _handle_summarize_resolution(
            user_text, previous_results, context
        )

    else:
        # Default: try to infer from description or user text
        return await _handle_default(user_text, step_description, previous_results, context)


# ─── Handler Functions ────────────────────────────────────────────────────────


async def _handle_ticket_retrieval(
    user_text: str,
    previous_results: dict,
    context: dict,
) -> dict[str, Any]:
    """Retrieve incident details with full knowledge context from ServiceNow."""
    # Extract incident number from context, previous results, or user text.
    # Uses a multi-strategy approach to handle any ticket ID format
    # (ServiceNow INC, JIRA PROJ-123, Salesforce CASE, etc.)
    incident_number = (
        context.get("incident_number")
        or context.get("ticket_id")
        or context.get("ticket_number")
        or context.get("case_id")
        or ""
    )
    if not incident_number:
        ticket_details = _get_ticket_from_previous(previous_results)
        incident_number = ticket_details.get("number", "")
    if not incident_number:
        # Try structured Context: line first (most reliable)
        incident_number = _extract_ticket_id_from_context_line(user_text)
    if not incident_number:
        # Try ServiceNow-specific regex
        incident_number = _extract_incident_number_from_text(user_text)
    if not incident_number:
        # Try any ticket ID pattern (JIRA, Salesforce, etc.)
        incident_number = _extract_any_ticket_id_from_text(user_text)

    if not incident_number:
        return _build_task_result(
            state="failed",
            text=(
                "No ticket/incident ID was supplied for this step. "
                "Please share the ticket number (e.g. INC0010001, PROJ-123) "
                "in the chat so the next retrieval attempt can succeed."
            ),
            data={
                "needs_user_input": True,
                "required_fields": [
                    {"name": "incident_number", "description": "Ticket or incident number (e.g. INC0010001, JIRA-123, CASE00001)"}
                ],
            },
        )

    # Fetch incident + related KB articles, similar incidents, problem records
    result = await ticket_retriever.get_incident_with_context(incident_number)

    if result.get("error"):
        return _build_task_result(
            state="failed",
            text=f"Failed to retrieve incident {incident_number}: {result['error']}",
            data=result,
        )

    return _build_task_result(
        state="completed",
        text=_format_incident_with_context_response(result),
        data=result,
    )


async def _handle_collect_ticket_and_history(
    user_text: str,
    previous_results: dict,
    context: dict,
) -> dict[str, Any]:
    """Merged Step 1 (NEW taxonomy): Collect Ticket Details & History.

    Pulls the incident-with-context (ticket fields + related KB / similar
    incidents / problem records) AND the full work-notes / comments
    history in a single A2A round-trip, returning a unified data dict so
    downstream steps see the union of both legacy Step-1 and Step-2
    outputs in their ``previous_results``.

    Data-dict shape on success::

        { incident, related_kb_articles, similar_incidents,
          related_problems, context_summary,            # incident half
          incident_number, total_entries, comments,     # history half
          # ...everything that legacy _handle_ticket_retrieval and
          # _handle_get_comments would have emitted, merged. }

    On retrieval failure we short-circuit with state="failed" — history
    has no meaning without the incident record.
    """
    # ── Incident-number resolution (mirrors _handle_ticket_retrieval) ──
    incident_number = (
        context.get("incident_number")
        or context.get("ticket_id")
        or context.get("ticket_number")
        or context.get("case_id")
        or ""
    )
    if not incident_number:
        ticket_details = _get_ticket_from_previous(previous_results)
        incident_number = ticket_details.get("number", "")
    if not incident_number:
        incident_number = _extract_ticket_id_from_context_line(user_text)
    if not incident_number:
        incident_number = _extract_incident_number_from_text(user_text)
    if not incident_number:
        incident_number = _extract_any_ticket_id_from_text(user_text)

    if not incident_number:
        return _build_task_result(
            state="failed",
            text=(
                "No ticket/incident ID was supplied for this step. "
                "Please share the ticket number (e.g. INC0010001, PROJ-123) "
                "in the chat so the next retrieval attempt can succeed."
            ),
            data={
                "needs_user_input": True,
                "required_fields": [
                    {"name": "incident_number", "description": "Ticket or incident number (e.g. INC0010001, JIRA-123, CASE00001)"}
                ],
            },
        )

    # ── Fetch incident + context AND comments in parallel ──
    # ``get_incident_with_context`` already fans out internally (KB,
    # similar incidents, problem records); ``get_comments`` is a single
    # journal-field lookup.  Running them in parallel keeps the merged
    # step's latency comparable to the legacy single-step versions.
    import asyncio as _asyncio
    incident_task = ticket_retriever.get_incident_with_context(incident_number)
    history_task = ticket_retriever.get_comments(incident_number)
    incident_result, history_result = await _asyncio.gather(
        incident_task, history_task, return_exceptions=False,
    )

    # Hard-fail when the incident itself can't be retrieved — history
    # alone has no meaning without the ticket record.
    if isinstance(incident_result, dict) and incident_result.get("error"):
        return _build_task_result(
            state="failed",
            text=f"Failed to retrieve incident {incident_number}: {incident_result['error']}",
            data=incident_result,
        )

    # Comments fetch failure is non-fatal — degrade gracefully with an
    # empty comments list so downstream steps still get the incident.
    if isinstance(history_result, dict) and history_result.get("error"):
        logger.warning(
            "[CollectAndHistory] get_comments failed for %s: %s — proceeding with empty history",
            incident_number, history_result["error"],
        )
        history_result = {
            "number": incident_number,
            "total_entries": 0,
            "comments": [],
        }

    # ── Merge: incident-context keys + history keys into one dict ──
    # ``incident_result`` already carries ``incident_number`` inside
    # ``context_summary``; ``history_result`` provides a top-level
    # ``number`` and ``total_entries``.  We surface both flat so
    # downstream consumers (e.g. analysis step's prompt builder) can
    # read them without descending into nested dicts.
    merged_data: dict[str, Any] = {}
    if isinstance(incident_result, dict):
        merged_data.update(incident_result)
    if isinstance(history_result, dict):
        # Don't let history's `number` collide with anything meaningful
        # on the incident half; alias it to incident_number explicitly.
        merged_data["incident_number"] = (
            history_result.get("number") or incident_number
        )
        merged_data["total_entries"] = history_result.get("total_entries", 0)
        merged_data["comments"] = history_result.get("comments", [])

    logger.info(
        "[CollectAndHistory] Merged retrieval OK — incident=%s kb=%d similar=%d "
        "problems=%d comments=%d",
        incident_number,
        len(merged_data.get("related_kb_articles") or []),
        len(merged_data.get("similar_incidents") or []),
        len(merged_data.get("related_problems") or []),
        len(merged_data.get("comments") or []),
    )

    # Compose chat-visible text: incident summary first, then history block.
    incident_text = _format_incident_with_context_response(incident_result)
    history_text = _format_comments_response(history_result)
    text = f"{incident_text}\n\n---\n\n{history_text}"

    return _build_task_result(
        state="completed",
        text=text,
        data=merged_data,
    )


async def _handle_search_tickets(
    user_text: str,
    previous_results: dict,
    context: dict,
) -> dict[str, Any]:
    """Search ServiceNow tickets using dynamic criteria from context."""
    # Build criteria from context fields passed by the conversation builder
    criteria: dict[str, Any] = {}

    for key in (
        "assigned_to", "assignee", "username", "user",
        "assignment_group", "group", "team",
        "opened_by", "caller",
        "priority", "state", "status",
        "category", "subcategory",
        "impact", "urgency",
        "keywords", "search", "query",
        "created_after", "since",
        "created_before", "before",
        "active",
    ):
        val = context.get(key)
        if val is not None:
            criteria[key] = val

    limit = int(context.get("limit", 20))

    if not criteria:
        # Try to extract from user text via simple patterns
        import re as _re
        user_match = _re.search(
            r"(?:assigned to|for user|for|by)\s+([A-Za-z0-9_.@\-]+)",
            user_text, _re.IGNORECASE,
        )
        if user_match:
            criteria["assigned_to"] = user_match.group(1)
        if not criteria:
            criteria["active"] = True  # default: show active tickets

    result = await ticket_retriever.search_incidents(
        criteria=criteria,
        limit=limit,
    )

    if result.get("error"):
        return _build_task_result(
            state="failed",
            text=f"Ticket search failed: {result['error']}",
            data=result,
        )

    count = result.get("count", 0)
    incidents = result.get("incidents", [])

    if count == 0:
        return _build_task_result(
            state="completed",
            text=f"No incidents found matching the criteria: {criteria}",
            data=result,
        )

    # Format a summary
    lines = [f"Found **{count}** incident(s):\n"]
    for inc in incidents[:20]:
        number = inc.get("number", "?")
        short_desc = inc.get("short_description", "No description")
        priority = inc.get("priority", "?")
        state = inc.get("state", "?")
        assigned = inc.get("assigned_to", "Unassigned")
        lines.append(
            f"- **{number}** (P{priority}, {state}) — {short_desc} "
            f"[Assigned: {assigned}]"
        )

    return _build_task_result(
        state="completed",
        text="\n".join(lines),
        data=result,
    )


async def _handle_get_comments(
    user_text: str,
    previous_results: dict,
    context: dict,
) -> dict[str, Any]:
    """Retrieve work notes/comments for an incident from ServiceNow (fallback for MCP)."""
    # Get incident number from context, previous results, or user text
    incident_number = (
        context.get("incident_number")
        or context.get("ticket_id")
        or context.get("ticket_number")
        or ""
    )
    if not incident_number:
        ticket_details = _get_ticket_from_previous(previous_results)
        incident_number = ticket_details.get("number", "")
    if not incident_number:
        incident_number = _extract_ticket_id_from_context_line(user_text)
    if not incident_number:
        incident_number = _extract_incident_number_from_text(user_text)
    if not incident_number:
        incident_number = _extract_any_ticket_id_from_text(user_text)

    if not incident_number:
        return _build_task_result(
            state="failed",
            text=(
                "No incident number is available to fetch comments for. "
                "Please share the incident number in the chat."
            ),
            data={
                "needs_user_input": True,
                "required_fields": [
                    {"name": "incident_number", "description": "Ticket or incident number (e.g. INC0010001, JIRA-123)"}
                ],
            },
        )

    result = await ticket_retriever.get_comments(incident_number)

    if result.get("error"):
        return _build_task_result(
            state="failed",
            text=f"Failed to retrieve comments for {incident_number}: {result['error']}",
            data=result,
        )

    return _build_task_result(
        state="completed",
        text=_format_comments_response(result),
        data=result,
    )


async def _handle_search_similar_tickets(
    user_text: str,
    previous_results: dict,
    context: dict,
) -> dict[str, Any]:
    """Step 3: Search enterprise knowledge for similar tickets."""
    # Extract ticket details from previous step results
    ticket_details = _get_ticket_from_previous(previous_results)
    ticket_description = ticket_details.get("short_description", "") or ticket_details.get("description", "") or user_text
    ticket_number = ticket_details.get("number", "")

    result = await ticket_analyzer.search_similar_tickets(
        ticket_description=ticket_description,
        ticket_number=ticket_number,
        category=ticket_details.get("category", ""),
    )

    return _build_task_result(
        state="completed",
        text=_format_similar_tickets_response(result),
        data=result,
    )


async def _handle_collect_github_url(
    user_text: str,
    context: dict,
) -> dict[str, Any]:
    """Step 4: Collect (and HITL-prompt for) the Git repository URL.

    The orchestrator is the source of truth for repo + branch + token.
    Even though the journey-builder may have asked for these values
    during conversational planning, the user can change repos at
    execution time, paste a wrong link, or omit the token. This handler
    therefore re-validates everything and **fails the step with a
    clear, structured ``needs_user_input`` payload** whenever any
    required value is missing or unusable.

    The execution service surfaces a failed step as the "Tool Failed"
    HITL dialog (Retry / Skip / Use Skill / Abort). The user can then
    supply the missing values in chat and click Retry — the next
    invocation will receive them via the executor-injected ``context``
    dict (Strategy 1 direct-field match in ``_call_agent_via_a2a``).
    """
    # Accept URL + branch + token from context (executor-injected) or
    # from prompt text. We deliberately do NOT scrape arbitrary URLs out
    # of free-form text any more — earlier versions accepted the first
    # http(s) URL they found, which once extracted a ServiceNow
    # ``api/now/table/sys_user/...`` URL from the upstream ticket data
    # and tried to "analyse" it as a repo. Now we only honour values
    # that arrived via well-known fields.
    repo_url = (
        context.get("repo_url")
        or context.get("repository_url")
        or context.get("git_url")
        or context.get("github_url")
        or context.get("gitlab_url")
        or ""
    ).strip()
    branch = (
        context.get("branch")
        or context.get("target_branch")
        or context.get("git_branch")
        or ""
    ).strip()
    github_token = (
        context.get("github_token")
        or context.get("git_token")
        or context.get("access_token")
        or ""
    ).strip()

    # As a last resort, ALSO scan free-form text — but only for values
    # that look like real git repo URLs (recognised git host or
    # git@/ssh://) AND not for ServiceNow/JIRA/Confluence/etc. URLs
    # that travel through the upstream context block.
    if not repo_url and user_text:
        repo_url = _extract_git_repo_url_from_text(user_text)
    if not branch and user_text:
        branch_match = re.search(
            r"branch[=:\s]+([A-Za-z0-9_./\-]+)", user_text, re.IGNORECASE
        )
        if branch_match:
            branch = branch_match.group(1).strip()

    # ── HITL: missing or unusable inputs → fail the step ──
    missing = _validate_repo_inputs(repo_url, branch)
    if missing:
        message = (
            "To analyze the right codebase for this fix, please share "
            "the following so the journey can continue:"
        )
        logger.info(
            "[CollectGitHub] Requesting input — repo_url=%r branch=%r "
            "token_present=%s missing=%s",
            repo_url,
            branch,
            bool(github_token),
            missing,
        )
        return _build_task_result(
            state="input-required",
            text=message,
            data={
                "needs_user_input": True,
                "repo_url": repo_url,
                "branch": branch or "main",
                "missing_fields": missing,
                "required_fields": [
                    {
                        "name": "repo_url",
                        "label": "GitHub repository URL",
                        "description": "e.g. https://github.com/org/repo",
                        "type": "string",
                        "required": True,
                    },
                    {
                        "name": "branch",
                        "label": "Target branch",
                        "description": "e.g. main, develop, release",
                        "type": "string",
                        "required": True,
                        "default": "main",
                    },
                    {
                        "name": "github_token",
                        "label": "GitHub Personal Access Token",
                        "description": "Required for private repos / PR creation. Leave blank for public repos.",
                        "type": "password",
                        "required": False,
                    },
                ],
            },
        )

    # ── Validate GitHub HTTPS URLs against the live API ──
    is_github_https = bool(
        re.match(r"^https?://(?:www\.)?github\.com/", repo_url, re.IGNORECASE)
    )
    if is_github_https:
        from app.handlers.github_client import GitHubClient

        client = GitHubClient(token=github_token or None)
        validation = client.validate_repo_access(repo_url)
        if validation.get("valid"):
            return _build_task_result(
                state="completed",
                text=(
                    f"Repository validated: {validation['repository']} "
                    f"(branch: {branch or validation['default_branch']})"
                ),
                data={
                    "repo_url": repo_url,
                    "branch": branch or validation.get("default_branch", "main"),
                    "github_token": github_token,
                    "validation": validation,
                },
            )
        # Validation failed — ask the user (via input-required HITL) for
        # a token or a corrected URL. The journey pauses with a form
        # rather than failing.
        return _build_task_result(
            state="input-required",
            text=(
                f"Could not access GitHub repository {repo_url}: "
                f"{validation.get('error', 'unknown error')}. "
                "If this is a private repository please provide a "
                "GITHUB_TOKEN with repo read access, or correct the URL."
            ),
            data={
                "needs_user_input": True,
                "repo_url": repo_url,
                "branch": branch,
                "missing_fields": ["github_token or corrected repo_url"],
                "validation": validation,
                "required_fields": [
                    {
                        "name": "repo_url",
                        "label": "GitHub repository URL",
                        "description": "Confirm or correct the URL",
                        "type": "string",
                        "required": True,
                        "default": repo_url,
                    },
                    {
                        "name": "github_token",
                        "label": "GitHub Personal Access Token",
                        "description": "PAT with repo scope",
                        "type": "password",
                        "required": True,
                    },
                ],
            },
        )

    # Non-GitHub repos are unsupported by the downstream analyzer/fixer
    # (which use the GitHub REST API). Ask the user (via input-required
    # HITL) for a GitHub URL.
    return _build_task_result(
        state="input-required",
        text=(
            f"The repository {repo_url} is not hosted on GitHub. The "
            "built-in code analyzer and fixer currently support only "
            "GitHub HTTPS URLs. Please share a GitHub HTTPS URL and a "
            "GITHUB_TOKEN with repo access."
        ),
        data={
            "needs_user_input": True,
            "repo_url": repo_url,
            "branch": branch or "main",
            "missing_fields": ["github_https_repo_url"],
            "required_fields": [
                {
                    "name": "repo_url",
                    "label": "GitHub repository URL",
                    "description": "https://github.com/org/repo",
                    "type": "string",
                    "required": True,
                },
                {
                    "name": "github_token",
                    "label": "GitHub Personal Access Token",
                    "description": "PAT with repo scope",
                    "type": "password",
                    "required": True,
                },
                {
                    "name": "branch",
                    "label": "Target branch",
                    "description": "e.g. main",
                    "type": "string",
                    "required": True,
                    "default": branch or "main",
                },
            ],
        },
    )


# ─── Repo URL helpers ────────────────────────────────────────────────────────

# Hosts we recognise as legitimate git-repo URL patterns. Any other host
# (ServiceNow, JIRA, Confluence, generic intranet portals, …) is rejected
# so we don't accidentally interpret a ticket-system URL as a repository.
_GIT_HOST_PATTERNS = (
    r"https?://(?:www\.)?github\.com/[\w\.\-]+/[\w\.\-]+(?:\.git)?",
    r"https?://(?:www\.)?gitlab\.com/[\w\.\-/]+",
    r"https?://(?:www\.)?bitbucket\.org/[\w\.\-]+/[\w\.\-]+(?:\.git)?",
    r"https?://dev\.azure\.com/[\w\.\-/]+",
    r"https?://[\w\.\-]+\.visualstudio\.com/[\w\.\-/]+",
    # SSH variants
    r"git@[\w\.\-]+:[\w\.\-/]+(?:\.git)?",
    r"ssh://git@[\w\.\-]+(?::\d+)?/[\w\.\-/]+(?:\.git)?",
)
_GIT_HOST_RE = re.compile("|".join(_GIT_HOST_PATTERNS))


def _extract_git_repo_url_from_text(text: str) -> str:
    """Return the first git-repo URL in *text*, or '' if none found.

    Only matches URLs whose host is a recognised git-hosting provider
    (GitHub, GitLab, Bitbucket, Azure DevOps, Visual Studio) or which
    use git@/ssh:// transport. URLs to ticket systems
    (ServiceNow, JIRA, Confluence, …) are intentionally NOT matched —
    those frequently appear in upstream context blocks and would
    otherwise be mistaken for repository URLs.
    """
    if not text:
        return ""
    match = _GIT_HOST_RE.search(text)
    if not match:
        return ""
    return match.group(0).rstrip(".,;)")


def _validate_repo_inputs(repo_url: str, branch: str) -> list[str]:
    """Return a list of human-readable missing/invalid input messages."""
    issues: list[str] = []
    if not repo_url:
        issues.append("Repository URL (e.g. https://github.com/org/repo)")
    elif not _GIT_HOST_RE.match(repo_url):
        issues.append(
            f"A valid git repository URL — '{repo_url}' is not recognised "
            "as a GitHub/GitLab/Bitbucket/Azure DevOps URL"
        )
    if not branch:
        issues.append("Target branch (e.g. main)")
    return issues


async def _handle_identify_fix_patterns(
    user_text: str,
    previous_results: dict,
    context: dict,
) -> dict[str, Any]:
    """Step 5: Identify fix patterns from similar tickets."""
    ticket_details = _get_ticket_from_previous(previous_results)
    similar_tickets = _get_from_previous(previous_results, "similar_tickets", "search_enterprise")

    result = await fix_planner.identify_fix_patterns(
        ticket_details=ticket_details,
        similar_tickets=similar_tickets,
    )

    return _build_task_result(
        state="completed",
        text=result.get("analysis", "Fix pattern analysis completed"),
        data=result,
    )


async def _handle_analyze_code(
    user_text: str,
    previous_results: dict,
    context: dict,
) -> dict[str, Any]:
    """Step 6: Analyze repository code structure."""
    # Get repo info from previous steps (Step 4 HITL response)
    repo_info = _get_from_previous(previous_results, "repo_url", "collect_github")
    repo_url = repo_info.get("repo_url", context.get("repo_url", ""))
    branch = repo_info.get("branch", context.get("branch", "main"))

    # Get token if provided via HITL
    github_token = repo_info.get("github_token", context.get("github_token", ""))
    if github_token:
        code_analyzer.set_token(github_token)

    # Get keywords from ticket and fix analysis
    ticket_details = _get_ticket_from_previous(previous_results)
    keywords = _extract_keywords(ticket_details, previous_results)

    result = await asyncio.to_thread(
        code_analyzer.analyze_repository,
        repo_url=repo_url,
        branch=branch,
        keywords=keywords,
    )

    # Hard fail the step when the analyzer reports an error (e.g. the
    # repository URL is non-GitHub or the GitHub API returned an
    # access error). The journey must stop instead of continuing with
    # empty/partial analysis data.
    if result.get("error"):
        return _build_task_result(
            state="failed",
            text=f"Code analysis failed: {result['error']}",
            data=result,
        )

    return _build_task_result(
        state="completed",
        text=_format_code_analysis_response(result),
        data=result,
    )


async def _handle_generate_fix_plan(
    user_text: str,
    previous_results: dict,
    context: dict,
) -> dict[str, Any]:
    """Step 7: Generate detailed fix plan."""
    ticket_details = _get_ticket_from_previous(previous_results)
    fix_patterns = _get_from_previous(previous_results, "analysis", "identify_fix")
    code_analysis = _get_from_previous(previous_results, "repository", "analyze_repository")
    repo_info = _get_from_previous(previous_results, "repo_url", "collect_github")

    repo_url = repo_info.get("repo_url", context.get("repo_url", ""))
    branch = repo_info.get("branch", context.get("branch", "main"))

    result = await fix_planner.generate_fix_plan(
        ticket_details=ticket_details,
        fix_patterns=fix_patterns,
        code_analysis=code_analysis,
        repo_url=repo_url,
        branch=branch,
    )

    # Pre-parse: extract the structured plan dict from the LLM text now
    # so downstream steps (Confirm Fix, Apply Fix) receive a dict in
    # output_data instead of having to re-parse a string-within-JSON.
    raw_plan_text = result.get("plan", "")
    structured = _coerce_plan_to_dict(raw_plan_text)
    if structured:
        result["structured_plan"] = structured
        # Also store the parsed plan dict back as the "plan" key so
        # downstream steps get a dict (not a raw string) from
        # _get_from_previous(..., "plan", ...) and don't need to re-parse.
        result["plan"] = structured
        logger.info(
            "[GenerateFixPlan] Pre-parsed structured plan: %d files_to_modify, "
            "%d files_to_create",
            len(structured.get("files_to_modify") or []),
            len(structured.get("files_to_create") or []),
        )
    else:
        logger.warning(
            "[GenerateFixPlan] Could not pre-parse structured plan from "
            "raw text (len=%d). Downstream steps will attempt re-parsing.",
            len(raw_plan_text),
        )

    return _build_task_result(
        state="completed",
        text=raw_plan_text or "Fix plan generated",
        data=result,
    )


async def _handle_analyze_and_generate_fix_plan(
    user_text: str,
    previous_results: dict,
    context: dict,
) -> dict[str, Any]:
    """Merged Step 4 (NEW taxonomy): Analyze Repository & Generate Fix Plan.

    Runs the code-analysis half (same as ``_handle_analyze_code``) and then
    immediately feeds the analysis into the fix-plan generator (same as
    ``_handle_generate_fix_plan``) — returning a single merged data dict so
    downstream steps (Confirm Fix Execution → Implement Fix → Resolve
    Ticket) see both halves on the single ``previous_results`` entry for
    this step.

    Data-dict shape on success (union of analysis + plan keys, plan wins on
    conflict)::

        { repository, branch, default_branch, file_tree, languages,
          relevant_files, total_files,                              # analysis
          plan, structured_plan, raw_plan_text,                     # plan
          ... }

    On analysis failure we short-circuit with state="failed" — we do NOT
    attempt fix-plan generation against a broken/empty repo (the planner
    would hallucinate paths that don't exist in the target repo).
    """
    # ── Step 4a: analyze repository ────────────────────────────────────
    # Mirror _handle_analyze_code so token-handling and keyword-extraction
    # behaviour stays consistent across the standalone and merged paths.
    repo_info = _get_from_previous(previous_results, "repo_url", "collect_github")
    repo_url = repo_info.get("repo_url", context.get("repo_url", ""))
    branch = repo_info.get("branch", context.get("branch", "main"))
    github_token = repo_info.get("github_token", context.get("github_token", ""))
    if github_token:
        code_analyzer.set_token(github_token)

    ticket_details = _get_ticket_from_previous(previous_results)
    keywords = _extract_keywords(ticket_details, previous_results)

    analysis_result = await asyncio.to_thread(
        code_analyzer.analyze_repository,
        repo_url=repo_url,
        branch=branch,
        keywords=keywords,
    )

    if analysis_result.get("error"):
        # Hard-fail just like _handle_analyze_code does — downstream
        # consumers depend on having a real repository tree.
        return _build_task_result(
            state="failed",
            text=f"Code analysis failed: {analysis_result['error']}",
            data=analysis_result,
        )

    logger.info(
        "[AnalyzeAndPlan] Analysis OK — repo=%s branch=%s files=%d "
        "relevant=%d; proceeding to fix-plan generation",
        analysis_result.get("repository", "?"),
        analysis_result.get("branch", "?"),
        analysis_result.get("total_files", 0),
        len(analysis_result.get("relevant_files") or []),
    )

    # ── Step 4b: generate fix plan using the just-computed analysis ────
    # We pass ``analysis_result`` directly rather than reading it back via
    # ``_get_from_previous`` (which would not find it — the analysis just
    # happened in-step, not in a prior step).
    fix_patterns = _get_from_previous(previous_results, "analysis", "identify_fix")
    plan_result = await fix_planner.generate_fix_plan(
        ticket_details=ticket_details,
        fix_patterns=fix_patterns,
        code_analysis=analysis_result,
        repo_url=repo_url,
        branch=branch,
    )

    # ── Pre-parse structured plan (mirrors _handle_generate_fix_plan) ──
    raw_plan_text = plan_result.get("plan", "") if isinstance(plan_result, dict) else ""
    structured = _coerce_plan_to_dict(raw_plan_text)
    if structured:
        plan_result["structured_plan"] = structured
        # Replace the string ``plan`` with the parsed dict so
        # _get_from_previous(..., "plan", ...) downstream returns a dict
        # rather than the raw LLM string.
        plan_result["plan"] = structured
        logger.info(
            "[AnalyzeAndPlan] Pre-parsed structured plan: %d files_to_modify, "
            "%d files_to_create",
            len(structured.get("files_to_modify") or []),
            len(structured.get("files_to_create") or []),
        )
    else:
        logger.warning(
            "[AnalyzeAndPlan] Could not pre-parse structured plan from "
            "raw text (len=%d). Downstream steps will attempt re-parsing.",
            len(raw_plan_text),
        )

    # ── Merge analysis + plan into a single response dict ──────────────
    # Plan keys win on conflict (they are the more specific second-half
    # output).  ``repository`` / ``branch`` already appear in both dicts
    # with the same value so no real conflict in practice.
    merged_data: dict[str, Any] = {**analysis_result}
    if isinstance(plan_result, dict):
        merged_data.update(plan_result)

    # Compose chat-visible text: short analysis summary + the fix plan
    # body, so the reviewer sees both halves in the step card.
    analysis_text = _format_code_analysis_response(analysis_result)
    text_body = raw_plan_text or "Fix plan generated"
    text = f"{analysis_text}\n\n---\n\n{text_body}"

    return _build_task_result(
        state="completed",
        text=text,
        data=merged_data,
    )


async def _handle_confirm_fix(
    user_text: str,
    previous_results: dict,
    context: dict,
) -> dict[str, Any]:
    """Step 8: Request user approval for fix execution (triggers HITL).

    Renders a Markdown summary of the structured fix plan (PR title,
    summary, per-file changes, tests, rollback, risk, commit message)
    so the chat panel shows an IDE-style review surface instead of a
    raw JSON blob.

    On the retry attempt (after the user submits the HITL approval form),
    the user's reply arrives in ``context["approval"]`` — NOT in
    ``user_text`` — because the executor merges ``provided_inputs`` into
    the data part, not into the prompt.
    """
    fix_plan = _get_from_previous(previous_results, "plan", "generate_fix_plan")
    ticket_details = _get_ticket_from_previous(previous_results)

    # ── Resolve structured plan (pre-parsed dict with files_to_modify) ──
    # Priority 1: structured_plan dict from Step 7's pre-parsing
    structured_plan: dict[str, Any] = {}
    if isinstance(fix_plan, dict):
        structured_plan = fix_plan.get("structured_plan") or {}
        if not structured_plan:
            od = fix_plan.get("output_data")
            if isinstance(od, dict):
                structured_plan = od.get("structured_plan") or {}
    # Priority 2: context (direct-injected fields)
    if not structured_plan:
        structured_plan = context.get("structured_plan") or {}
    # Priority 3: parse from upstream output block
    if not structured_plan:
        upstream = _extract_upstream_output_data(user_text)
        structured_plan = upstream.get("structured_plan") or {}
        if not structured_plan and upstream:
            # Upstream itself might be the structured plan
            structured_plan = _coerce_plan_to_dict(upstream)
    # Priority 4: fall back to _coerce_plan_to_dict on fix_plan
    if not structured_plan:
        structured_plan = _coerce_plan_to_dict(fix_plan)

    logger.info(
        "[ConfirmFix] structured_plan keys=%s, files_to_modify=%d, files_to_create=%d",
        list(structured_plan.keys())[:6] if structured_plan else "EMPTY",
        len(structured_plan.get("files_to_modify") or []),
        len(structured_plan.get("files_to_create") or []),
    )

    # Approval comes ONLY from the HITL data part (context), NOT from
    # user_text — the synthesised step prompt itself contains words like
    # "confirm" / "approve" which would falsely match.
    approval_value = str(
        context.get("approval")
        or context.get("approved")
        or context.get("decision")
        or ""
    ).lower().strip()

    if approval_value and any(
        word in approval_value
        for word in ["yes", "approve", "approved", "confirm", "proceed", "go ahead", "true"]
    ):
        return _build_task_result(
            state="completed",
            text="✅ Fix execution **approved**. Proceeding with code changes.",
            data={"approved": True, "fix_plan": fix_plan, "structured_plan": structured_plan},
        )

    if approval_value and any(
        word in approval_value
        for word in ["no", "reject", "rejected", "cancel", "stop", "false"]
    ):
        return _build_task_result(
            state="completed",
            text="🛑 Fix execution **rejected**. No code changes will be made.",
            data={"approved": False, "fix_plan": fix_plan, "structured_plan": structured_plan},
        )

    # Request approval (triggers HITL)
    summary_md = _summarise_fix_plan_markdown(
        fix_plan, ticket_details, pre_resolved=structured_plan
    )

    return _build_task_result(
        state="completed",
        text=summary_md,
        data={
            "needs_user_input": True,
            "input_type": "approval",
            "fix_plan": fix_plan,
            "structured_plan": structured_plan,
            "required_fields": [
                {
                    "name": "approval",
                    "description": "Approve (yes) or reject (no) the fix plan",
                },
            ],
        },
    )


async def _handle_apply_fix(
    user_text: str,
    previous_results: dict,
    context: dict,
) -> dict[str, Any]:
    """Step 9: Apply the code fix and create a PR."""
    # Check approval — look both in the confirm-fix step output and context
    approval = _get_from_previous(previous_results, "approved", "confirm_fix")
    if isinstance(approval, dict) and not approval.get("approved", True):
        return _build_task_result(
            state="completed",
            text="Fix was not approved. No code changes applied.",
            data={"skipped": True, "reason": "User rejected fix plan"},
        )

    # ── Gather fix plan from multiple sources ──
    # Priority: structured from previous results → from context → from prompt text
    fix_plan: Any = None

    # 1. Try getting it from previous step results
    for plan_key in ("plan", "fix_plan", "structured_plan"):
        for hint in ("generate_fix_plan", "confirm_fix", "fix_plan"):
            candidate = _get_from_previous(previous_results, plan_key, hint)
            if candidate:
                fix_plan = candidate
                break
        if fix_plan:
            break

    # 2. Try context (direct-injected fields from executor)
    if not fix_plan:
        fix_plan = context.get("fix_plan") or context.get("plan") or context.get("structured_plan")

    # 3. Last resort: re-parse upstream output from the synthesized prompt
    if not fix_plan:
        upstream = _extract_upstream_output_data(user_text)
        fix_plan = upstream.get("plan") or upstream.get("fix_plan") or upstream.get("structured_plan")
        if not fix_plan and upstream:
            # The whole upstream blob may itself be a plan dict
            if "files_to_modify" in upstream or "summary" in upstream:
                fix_plan = upstream

    logger.info(
        "[ApplyFix] fix_plan resolved: type=%s, non_empty=%s",
        type(fix_plan).__name__ if fix_plan else "None",
        bool(fix_plan),
    )

    # ── Gather repo info ──
    repo_info = _get_from_previous(previous_results, "repo_url", "collect_github")
    if not repo_info or not repo_info.get("repo_url"):
        upstream = _extract_upstream_output_data(user_text) if not repo_info else {}
        repo_info = {
            "repo_url": upstream.get("repo_url", context.get("repo_url", "")),
            "branch": upstream.get("branch", context.get("branch", "main")),
            "github_token": upstream.get("github_token", context.get("github_token", "")),
        }
    ticket_details = _get_ticket_from_previous(previous_results)

    repo_url = repo_info.get("repo_url", context.get("repo_url", ""))
    branch = repo_info.get("branch", context.get("branch", "main"))
    ticket_number = ticket_details.get("number", context.get("ticket_number", "INC0000000"))

    # Get token if provided
    github_token = repo_info.get("github_token", context.get("github_token", ""))
    if github_token:
        code_fixer.set_token(github_token)

    # ── Parse file changes ──
    file_changes = _parse_file_changes(fix_plan) if fix_plan else []

    # Retry via _coerce_plan_to_dict if first attempt fails
    if not file_changes and fix_plan:
        structured = _coerce_plan_to_dict(fix_plan)
        if structured:
            file_changes = _parse_file_changes(structured)

    if not file_changes and fix_plan:
        # Log what we got so we can diagnose parse failures
        if isinstance(fix_plan, dict):
            top_keys = list(fix_plan.keys())[:15]
            inner_plan = fix_plan.get("plan", "")
            logger.warning(
                "[ApplyFix] _parse_file_changes returned []. "
                "fix_plan top-level keys=%s, plan field type=%s, plan[:300]=%r",
                top_keys, type(inner_plan).__name__,
                (inner_plan[:300] if isinstance(inner_plan, str) else str(inner_plan)[:300]),
            )
        else:
            logger.warning(
                "[ApplyFix] _parse_file_changes returned []. fix_plan type=%s, [:300]=%r",
                type(fix_plan).__name__,
                str(fix_plan)[:300],
            )

    if not file_changes:
        # Get raw plan text for the code fixer to work with
        plan_text = ""
        if isinstance(fix_plan, dict):
            plan_text = fix_plan.get("plan", "") or fix_plan.get("analysis", "") or json.dumps(fix_plan, indent=2, default=str)
        elif isinstance(fix_plan, str):
            plan_text = fix_plan

        if not plan_text:
            # Try extracting from user_text itself (the full synthesized prompt)
            plan_text = user_text

        if plan_text and len(plan_text) > 20:
            logger.warning(
                "[ApplyFix] Could not parse structured file changes. "
                "Using LLM to extract actionable changes (%d chars plan).",
                len(plan_text),
            )
            # Use LLM to convert raw plan text into structured file changes
            # Include actual repo file tree so the LLM uses real paths
            upstream_all = _extract_upstream_output_data(user_text)
            relevant_files = upstream_all.get("relevant_files", [])
            file_tree = upstream_all.get("file_tree", [])
            file_changes = await _extract_changes_via_llm(
                plan_text, repo_url, branch, ticket_number,
                relevant_files=relevant_files, file_tree=file_tree,
            )

            if not file_changes:
                return _build_task_result(
                    state="failed",
                    text=(
                        "Could not extract actionable file changes from the fix plan. "
                        "The plan may be too abstract or missing specific code modifications. "
                        "Please refine the fix plan with concrete before/after code changes."
                    ),
                    data={
                        "error": "No actionable file changes could be extracted",
                        "plan_length": len(plan_text),
                    },
                )

        else:
            return _build_task_result(
                state="failed",
                text=(
                    "Could not find fix plan data from previous steps. "
                    "The generate-fix-plan step output may not have been passed downstream. "
                    "Please re-run the journey from 'Generate Fix Plan'."
                ),
                data={
                    "error": "No fix plan available",
                    "previous_result_keys": list(previous_results.keys()),
                    "context_keys": list(context.keys()),
                    "user_text_length": len(user_text),
                },
            )

    result = await asyncio.to_thread(
        code_fixer.apply_fix,
        repo_url=repo_url,
        branch=branch,
        ticket_number=ticket_number,
        fix_plan=fix_plan if isinstance(fix_plan, dict) else {"summary": str(fix_plan)[:4000]},
        file_changes=file_changes,
    )

    if result.get("success"):
        pr_url = result["pull_request"]["url"]
        return _build_task_result(
            state="completed",
            text=f"Code fix applied successfully!\n\nPull Request: {pr_url}\nBranch: {result['pull_request']['branch']}\n\nThe PR is ready for review and merge.",
            data=result,
        )
    else:
        return _build_task_result(
            state="failed",
            text=f"Failed to apply code fix: {result.get('error', 'Unknown error')}",
            data=result,
        )


async def _handle_confirm_resolve(
    user_text: str,
    previous_results: dict,
    context: dict,
) -> dict[str, Any]:
    """Step: Confirm ticket resolution with user before closing.

    Shows a summary of changes applied and asks for user approval
    to resolve the ServiceNow ticket.
    """
    ticket_details = _get_ticket_from_previous(previous_results)
    incident_number = ticket_details.get("number", context.get("incident_number", ""))

    # Check if user already provided approval via HITL
    approval_value = str(
        context.get("approval")
        or context.get("approved")
        or context.get("decision")
        or ""
    ).lower().strip()

    if approval_value and any(
        word in approval_value
        for word in ["yes", "approve", "approved", "confirm", "proceed", "go ahead", "true", "resolve"]
    ):
        return _build_task_result(
            state="completed",
            text="\u2705 Ticket resolution **approved**. Proceeding to resolve the ServiceNow ticket.",
            data={"approved": True, "incident_number": incident_number},
        )

    if approval_value and any(
        word in approval_value
        for word in ["no", "reject", "rejected", "cancel", "stop", "false"]
    ):
        return _build_task_result(
            state="completed",
            text="\U0001f6d1 Ticket resolution **declined**. The ticket will remain open.",
            data={"approved": False, "incident_number": incident_number},
        )

    # Gather PR info for the summary
    apply_result = _get_from_previous(previous_results, "pull_request", "apply")
    pr_url = ""
    if isinstance(apply_result, dict):
        pr_info = apply_result.get("pull_request", {})
        pr_url = pr_info.get("url", "") if isinstance(pr_info, dict) else ""

    # Build a summary of what was done
    summary_lines = [
        f"## Confirm Ticket Resolution\n",
        f"**Incident:** {incident_number}",
        f"**Description:** {ticket_details.get('short_description', 'N/A')}\n",
    ]
    if pr_url:
        summary_lines.append(f"**Pull Request:** [{pr_url}]({pr_url})\n")
    summary_lines.append(
        "\n---\n\n"
        "The code fix has been applied and a PR has been created. "
        "Would you like to **resolve** this ServiceNow ticket?\n\n"
        "Reply **yes** to resolve or **no** to keep it open."
    )
    summary_md = "\n".join(summary_lines)

    return _build_task_result(
        state="completed",
        text=summary_md,
        data={
            "needs_user_input": True,
            "input_type": "approval",
            "incident_number": incident_number,
            "pr_url": pr_url,
            "required_fields": [
                {
                    "name": "approval",
                    "description": "Approve (yes) to resolve the ticket, or reject (no) to keep it open",
                },
            ],
        },
    )


async def _handle_update_ticket(
    user_text: str,
    previous_results: dict,
    context: dict,
) -> dict[str, Any]:
    """Step 6 (NEW taxonomy): Resolve Ticket — HITL approval gate.

    First invocation triggers HITL to ask the user for explicit
    confirmation before transitioning the ServiceNow incident.  On
    retry (after the user responds via the HITL form), the answer
    arrives in ``context['approval']`` and we perform the update.

    The two HITL gates in the journey are:
      * Step 4 (Confirm Fix Execution) — pre-PR approval
      * Step 6 (Resolve Ticket)         — pre-ServiceNow-update approval

    On successful update the confirmation message ends with
    *"Incident is now resolved."* (NOT "closed") — the ServiceNow
    incident state is set to ``6`` (Resolved) rather than ``7`` (Closed),
    so the wording must match the actual state transition.
    """
    ticket_details = _get_ticket_from_previous(previous_results)
    incident_number = ticket_details.get("number", context.get("incident_number", ""))

    if not incident_number:
        return _build_task_result(
            state="failed",
            text="Cannot update ticket — incident number not found in context.",
            data={"error": "missing_incident_number"},
        )

    # ── Gather PR info from the implement-fix step ──
    apply_result = _get_from_previous(previous_results, "pull_request", "apply")
    pr_url = ""
    pr_branch = ""
    if isinstance(apply_result, dict):
        pr_info = apply_result.get("pull_request", {})
        if isinstance(pr_info, dict):
            pr_url = pr_info.get("url", "")
            pr_branch = pr_info.get("branch", "")

    # ── Check for user approval (HITL response) ──
    approval_value = str(
        context.get("approval")
        or context.get("approved")
        or context.get("decision")
        or ""
    ).lower().strip()

    if approval_value and any(
        word in approval_value
        for word in ["no", "reject", "rejected", "cancel", "stop", "false"]
    ):
        return _build_task_result(
            state="completed",
            text="\U0001f6d1 Ticket resolution **declined**. The ticket will remain open.",
            data={
                "skipped": True,
                "reason": "User declined resolution",
                "incident_number": incident_number,
            },
        )

    if approval_value and any(
        word in approval_value
        for word in ["yes", "approve", "approved", "confirm", "proceed", "go ahead", "true", "resolve"]
    ):
        # User approved — fall through to perform the resolution.
        pass
    else:
        # No approval yet — trigger HITL with a short summary card.
        pr_note = f" PR: {pr_url}" if pr_url else ""
        summary_md = (
            f"Fix applied for {incident_number}.{pr_note}\n\n"
            "Ready to resolve this ticket. Reply **yes** to resolve or "
            "**no** to keep open."
        )
        return _build_task_result(
            state="completed",
            text=summary_md,
            data={
                "needs_user_input": True,
                "input_type": "approval",
                "incident_number": incident_number,
                "pr_url": pr_url,
                "required_fields": [
                    {
                        "name": "approval",
                        "description": "yes to resolve, no to keep open",
                    },
                ],
            },
        )

    # ── User approved — perform the ServiceNow resolution ──
    work_notes = "Automated fix applied via ITSM Engineering flow."
    if pr_url:
        work_notes += f"\nPull Request: {pr_url}"
    if pr_branch:
        work_notes += f"\nBranch: {pr_branch}"

    close_notes = (
        f"Incident resolved via automated code fix. PR: {pr_url}"
        if pr_url
        else "Incident resolved via automated fix."
    )

    result = await ticket_retriever.update_incident(
        incident_number=incident_number,
        state="6",  # ServiceNow state "Resolved"
        work_notes=work_notes,
        close_notes=close_notes,
        close_code="Solution provided",
    )

    if result.get("error"):
        return _build_task_result(
            state="failed",
            text=f"Failed to update ServiceNow ticket: {result['error']}",
            data=result,
        )

    # Closing message says "resolved" (NOT "closed") — the ServiceNow
    # state transition is 6=Resolved, not 7=Closed, so the wording must
    # match the actual state.  Changing this string requires changing
    # the state code above accordingly.
    confirmation = (
        f"\u2705 ServiceNow ticket **{incident_number}** updated to "
        "Resolved.\n\nWork notes added with PR reference. Incident is "
        "now resolved."
    )

    return _build_task_result(
        state="completed",
        text=confirmation,
        data={
            "incident_number": incident_number,
            "new_state": "Resolved",
            "pr_url": pr_url,
            "pr_branch": pr_branch,
            "work_notes": work_notes,
            "close_notes": close_notes,
        },
    )


async def _handle_summarize_resolution(
    user_text: str,
    previous_results: dict,
    context: dict,
) -> dict[str, Any]:
    """Step 7 (NEW taxonomy): Summarize Resolution.

    Synthesizes a stakeholder-ready closure report from ALL prior step
    outputs.  Pulls:

      * Incident details + history from the merged collect step
      * Fix-pattern analysis
      * Analysis + structured fix plan from the merged analyze step
      * Pull request reference from the implement-fix step
      * ServiceNow resolution status from the resolve-ticket step

    Returns a single markdown report plus a flat data dict so the chat
    panel renders the report inline and the audit log retains the
    structured fields.  This step is deterministic — it does NOT call
    the LLM; we keep the per-section content straight from upstream so
    the closure record matches exactly what was executed.
    """
    # ── Pull every upstream artifact (graceful on missing fields) ──
    ticket_details = _get_ticket_from_previous(previous_results)
    incident_number = (
        ticket_details.get("number")
        or context.get("incident_number")
        or ""
    )

    # Fix-pattern analysis (Step 2 in new taxonomy)
    fix_patterns = _get_from_previous(previous_results, "analysis", "identify_fix")

    # Repo analysis + structured plan (Step 3 — merged step)
    analysis = _get_from_previous(previous_results, "repository", "analyze_repository")
    structured_plan: dict[str, Any] = {}
    plan_holder = _get_from_previous(previous_results, "structured_plan", "analyze_repository")
    if isinstance(plan_holder, dict):
        structured_plan = plan_holder.get("structured_plan") or plan_holder.get("plan") or {}
    if not structured_plan:
        # Try the legacy two-step taxonomy as well (`generate_fix_plan`)
        plan_holder = _get_from_previous(previous_results, "structured_plan", "generate_fix_plan")
        if isinstance(plan_holder, dict):
            structured_plan = plan_holder.get("structured_plan") or plan_holder.get("plan") or {}
    if not structured_plan:
        # Last resort: try to coerce whatever ``plan`` looks like into a
        # dict, mirroring _handle_confirm_fix's fallback cascade.
        plan_candidate = _get_from_previous(previous_results, "plan", "generate_fix_plan")
        structured_plan = _coerce_plan_to_dict(plan_candidate) or {}

    # PR result (Step 5 — Implement Fix)
    apply_result = _get_from_previous(previous_results, "pull_request", "apply")
    pr_url = ""
    pr_branch = ""
    if isinstance(apply_result, dict):
        pr_info = apply_result.get("pull_request", {})
        if isinstance(pr_info, dict):
            pr_url = pr_info.get("url", "")
            pr_branch = pr_info.get("branch", "")

    # Ticket resolution (Step 6 — Resolve Ticket)
    resolve_result = _get_from_previous(previous_results, "new_state", "update")
    if not resolve_result:
        resolve_result = _get_from_previous(previous_results, "new_state", "resolve")
    resolved_state = ""
    if isinstance(resolve_result, dict):
        resolved_state = resolve_result.get("new_state", "")

    # ── Build the closure report (markdown) ──
    short_desc = ticket_details.get("short_description", "N/A") if isinstance(ticket_details, dict) else "N/A"
    priority = ticket_details.get("priority", "N/A") if isinstance(ticket_details, dict) else "N/A"
    category = ticket_details.get("category", "N/A") if isinstance(ticket_details, dict) else "N/A"

    files_to_modify = structured_plan.get("files_to_modify") or [] if isinstance(structured_plan, dict) else []
    files_to_create = structured_plan.get("files_to_create") or [] if isinstance(structured_plan, dict) else []
    plan_summary = structured_plan.get("summary") if isinstance(structured_plan, dict) else None
    risk = structured_plan.get("risk") if isinstance(structured_plan, dict) else None

    repo_name = ""
    branch_name = ""
    languages: dict[str, Any] = {}
    if isinstance(analysis, dict):
        repo_name = analysis.get("repository", "")
        branch_name = analysis.get("branch", "")
        langs = analysis.get("languages")
        if isinstance(langs, dict):
            languages = langs

    fix_pattern_summary = ""
    if isinstance(fix_patterns, dict):
        fix_pattern_summary = (
            fix_patterns.get("summary")
            or fix_patterns.get("analysis")
            or ""
        )
        if isinstance(fix_pattern_summary, dict):
            fix_pattern_summary = str(fix_pattern_summary)[:500]

    lines: list[str] = [
        f"# ITSM Resolution Summary — {incident_number or 'Unknown Incident'}",
        "",
        "## Incident",
        f"- **Number:** {incident_number or 'N/A'}",
        f"- **Description:** {short_desc}",
        f"- **Priority:** {priority}",
        f"- **Category:** {category}",
        "",
        "## Fix Identification",
    ]
    if fix_pattern_summary:
        lines.append(f"{fix_pattern_summary}")
    else:
        lines.append("_No fix-pattern summary captured from upstream._")
    lines.extend([
        "",
        "## Repository Analysis",
        f"- **Repository:** {repo_name or 'N/A'}",
        f"- **Branch:** {branch_name or 'N/A'}",
    ])
    if languages:
        lang_summary = ", ".join(sorted(languages.keys())[:5]) if isinstance(languages, dict) else str(languages)
        lines.append(f"- **Languages:** {lang_summary}")
    lines.extend([
        "",
        "## Fix Plan",
        f"- **Summary:** {plan_summary or 'N/A'}",
        f"- **Risk:** {risk or 'N/A'}",
        f"- **Files Modified:** {len(files_to_modify)}",
        f"- **Files Created:** {len(files_to_create)}",
    ])
    if files_to_modify:
        lines.append("")
        lines.append("**Files to Modify:**")
        for f in files_to_modify[:10]:
            if isinstance(f, dict):
                lines.append(f"- `{f.get('file_path') or f.get('path') or '?'}`")
            else:
                lines.append(f"- `{f}`")
    if files_to_create:
        lines.append("")
        lines.append("**Files to Create:**")
        for f in files_to_create[:10]:
            if isinstance(f, dict):
                lines.append(f"- `{f.get('file_path') or f.get('path') or '?'}`")
            else:
                lines.append(f"- `{f}`")
    lines.extend([
        "",
        "## Pull Request",
    ])
    if pr_url:
        lines.append(f"- **URL:** [{pr_url}]({pr_url})")
        if pr_branch:
            lines.append(f"- **Branch:** `{pr_branch}`")
    else:
        lines.append("_No pull request reference captured from upstream._")
    lines.extend([
        "",
        "## ServiceNow Resolution",
        f"- **Final State:** {resolved_state or 'Resolved'}",
    ])
    if pr_url:
        lines.append(f"- **Work Note Reference:** PR {pr_url}")
    lines.extend([
        "",
        "---",
        "",
        "Incident is now **resolved** and the ServiceNow record carries a "
        "pointer to the pull request for the applied fix.  End of journey.",
    ])

    report_md = "\n".join(lines)

    # Flat data dict for the audit log / downstream consumers
    summary_data: dict[str, Any] = {
        "incident_number": incident_number,
        "short_description": short_desc,
        "priority": priority,
        "category": category,
        "fix_pattern_summary": fix_pattern_summary,
        "repository": repo_name,
        "branch": branch_name,
        "languages": languages,
        "plan_summary": plan_summary,
        "risk": risk,
        "files_to_modify_count": len(files_to_modify),
        "files_to_create_count": len(files_to_create),
        "pr_url": pr_url,
        "pr_branch": pr_branch,
        "resolved_state": resolved_state or "Resolved",
        "report_markdown": report_md,
    }

    logger.info(
        "[SummarizeResolution] Composed closure report for %s — files_modified=%d, files_created=%d, pr=%s, state=%s",
        incident_number or "?",
        len(files_to_modify),
        len(files_to_create),
        pr_url or "<none>",
        resolved_state or "Resolved",
    )

    return _build_task_result(
        state="completed",
        text=report_md,
        data=summary_data,
    )


async def _handle_default(
    user_text: str,
    step_description: str,
    previous_results: dict,
    context: dict,
) -> dict[str, Any]:
    """Default handler when step cannot be routed."""
    return _build_task_result(
        state="completed",
        text=f"Processed request. Step description: {step_description}. Input: {user_text[:500]}",
        data={"raw_input": user_text, "step_description": step_description},
    )


# ─── Plain A2A Intent Classification ──────────────────────────────────────────


def _infer_intent_from_plain_text(text: str) -> str:
    """Classify a plain-language A2A message into a canonical step name.

    When a standard A2A client sends a natural-language request (instead of
    the IH executor's structured ``You are executing Step N: ...`` prompt),
    this function maps it to one of the known step names so the existing
    routing chain in ``_route_message()`` can handle it.

    Returns an empty string if no intent can be determined.
    """
    t = text.lower()

    # ── Ticket retrieval (single ticket) ──
    if any(k in t for k in (
        "get incident", "get ticket", "fetch incident", "fetch ticket",
        "retrieve incident", "retrieve ticket", "ticket details",
        "incident details", "lookup incident", "lookup ticket",
        "show incident details",
    )):
        return "collect ticket details"

    # ── Ticket search (list/browse) ──
    if any(k in t for k in (
        "search ticket", "search incident", "list ticket", "list incident",
        "find ticket", "find incident", "my ticket", "assigned ticket",
        "show ticket", "show incident", "browse ticket", "open ticket",
        "active incident",
    )):
        return "search ticket"

    # ── Work notes / comments ──
    if any(k in t for k in (
        "work notes", "comments for", "ticket history", "ticket comments",
        "get comments", "fetch comments", "incident history",
    )):
        return "fetch ticket history"

    # ── Similar tickets / enterprise knowledge ──
    if any(k in t for k in (
        "similar ticket", "similar incident", "enterprise knowledge",
        "knowledge base", "past resolution", "related ticket",
    )):
        return "search enterprise knowledge"

    # ── GitHub repo collection ──
    if any(k in t for k in (
        "github repo", "repository url", "collect repo", "repo setup",
        "git repo", "clone repo",
    )):
        return "collect github"

    # ── Fix pattern identification ──
    if any(k in t for k in (
        "fix pattern", "identify fix", "resolution pattern",
    )):
        return "identify fix pattern"

    # ── Code analysis ──
    if any(k in t for k in (
        "analyze code", "analyse code", "code analysis",
        "analyze repo", "analyse repo", "repository analysis",
        "scan code", "review code",
    )):
        return "analyze repository"

    # ── Fix plan generation ──
    if any(k in t for k in (
        "fix plan", "generate plan", "create plan", "plan fix",
        "remediation plan",
    )):
        return "generate fix plan"

    # ── Apply fix / PR creation ──
    if any(k in t for k in (
        "apply fix", "create pr", "pull request", "push fix",
        "commit fix", "apply code",
    )):
        return "apply code fix"

    # ── Update / resolve ticket ──
    if any(k in t for k in (
        "update ticket", "close ticket", "resolve ticket",
        "update incident", "close incident", "resolve incident",
        "update servicenow", "mark resolved",
    )):
        return "update servicenow"

    # ── Confirm fix (approval) ──
    if any(k in t for k in (
        "confirm fix", "approve fix", "review fix",
    )):
        return "confirm fix"

    # ── Confirm resolution ──
    if any(k in t for k in (
        "confirm resolve", "confirm closure", "confirm resolution",
    )):
        return "confirm resolve"

    return ""


# ─── Helper Functions ─────────────────────────────────────────────────────────


def _extract_text(message: dict[str, Any]) -> str:
    """Extract text content from A2A message (handles both 'kind' and 'type')."""
    parts = message.get("parts", []) or []
    texts = []
    for part in parts:
        if not isinstance(part, dict):
            continue
        kind = part.get("kind") or part.get("type")
        if kind == "text":
            texts.append(part.get("text", ""))
        elif kind == "data":
            data = part.get("data", {})
            if isinstance(data, dict):
                # Pull common prompt-like fields out of structured data parts
                for fname in ("input", "prompt", "query", "text", "message"):
                    val = data.get(fname)
                    if isinstance(val, str) and val.strip():
                        texts.append(val)
                        break
        elif part.get("text"):
            texts.append(part["text"])
    return " ".join([t for t in texts if t]) if texts else str(message.get("text", ""))


def _parse_prompt_for_step_context(text: str) -> tuple[str, str]:
    """Parse Integration Hub's _build_task_prompt output for step context.

    The execution service builds prompts shaped like::

        You are executing Step 3: Search Enterprise Knowledge

        Step Description:
        Search the enterprise knowledge base ...

    Returns (step_name, step_description).
    """
    if not text:
        return "", ""
    import re

    name = ""
    description = ""

    # The execution service builds the prompt as
    #     f"You are executing Step {step.step_number}: {step.name}"
    # where ``step.step_number`` is itself a string like ``"Step: 1"`` (it
    # comes straight from the EXECUTION_PAYLOAD ``"Step No."`` field). The
    # rendered first line therefore looks like one of:
    #   "You are executing Step Step: 1: Collect Ticket Details"   ← common
    #   "You are executing Step 1: Collect Ticket Details"          ← legacy
    #   "You are executing Step: 1: Collect Ticket Details"
    # Be tolerant of all three so the router never silently degrades to
    # the default handler when the upstream payload uses the canonical
    # ``"Step: N"`` numbering convention.
    name_match = re.search(
        r"You are executing\s+(?:Step[:\s]*)+\d+\s*[:\-]\s*(.+)",
        text,
        re.IGNORECASE,
    )
    if name_match:
        name = name_match.group(1).strip().splitlines()[0].strip()

    desc_match = re.search(
        r"Step Description:\s*\n+(.+?)(?:\n\s*\n|$)", text, re.IGNORECASE | re.DOTALL
    )
    if desc_match:
        description = desc_match.group(1).strip()

    return name, description


def _extract_upstream_output_data(text: str) -> dict[str, Any]:
    """Recover the upstream ``output_data`` JSON appended by the executor.

    The Integration Hub's ``_call_agent_via_a2a`` Strategy 2 prompt
    enrichment appends a block to the synthesised input::

        --- Upstream Step Output ---
        { ... aggregated upstream output_data ... }

    We pull that JSON object back out so the orchestrator's handlers
    can navigate ticket details, repo info, etc. produced by earlier
    steps in the journey.
    """
    if not text:
        return {}
    import re

    # Locate the marker, then brace-balance from the first '{' onwards so
    # nested JSON objects (e.g. ``{"incident": {...}, "similar_incidents": [...]}``)
    # are captured in full. A naive non-greedy regex (``\{.*?\}``) stops at
    # the first ``}`` and produces invalid JSON.
    marker = re.search(r"---\s*Upstream Step Output\s*---\s*\n+", text)
    if not marker:
        return {}
    start = text.find("{", marker.end())
    if start == -1:
        return {}

    depth = 0
    in_string = False
    escape = False
    end = -1
    for i in range(start, len(text)):
        ch = text[i]
        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    if end == -1:
        return {}
    raw = text[start:end]
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, ValueError) as exc:
        logger.debug(
            "[A2A_ROUTE] Could not parse upstream JSON block (%d chars): %s",
            len(raw), exc,
        )
        return {}


def _normalise_previous_results(previous_results: Any) -> dict[str, Any]:
    """Convert previous_results (list-of-dicts or dict) to a dict keyed by step id.

    The handlers in this agent expect a dict keyed by step id whose
    values include the upstream ``output_data``. This helper flattens
    both shapes into the dict form.
    """
    if not previous_results:
        return {}
    if isinstance(previous_results, dict):
        return previous_results
    if isinstance(previous_results, list):
        result: dict[str, Any] = {}
        for idx, item in enumerate(previous_results, start=1):
            if not isinstance(item, dict):
                continue
            step_id = (
                item.get("step_id")
                or item.get("step_number")
                or item.get("id")
                or f"step_{idx}"
            )
            # Merge output_data so downstream handlers can find ticket data
            merged = dict(item)
            output_data = item.get("output_data")
            if isinstance(output_data, dict):
                for k, v in output_data.items():
                    merged.setdefault(k, v)
            result[str(step_id)] = merged
        return result
    return {}


def _build_task_result(state: str, text: str, data: dict | None = None) -> dict[str, Any]:
    """Build a standard A2A task result (uses 'kind' per A2A spec)."""
    parts: list[dict[str, Any]] = [{"kind": "text", "text": text}]
    if data:
        parts.append({"kind": "data", "data": data})

    artifacts = [{"name": "result", "parts": parts}]

    return {
        "status": {"state": state, "message": text[:200]},
        "artifacts": artifacts,
    }


# ─── Incident-number extraction (skips example placeholders) ────────────────

# Regex captures all INC<7+ digits> tokens together with a small look-behind
# of trailing context so we can reject ones that follow "e.g.", "example",
# "for example", "such as", or appear inside parentheses introduced by these
# markers — those are documentation hints embedded by upstream prompts and
# MUST NOT be interpreted as the user's actual incident number.
_INC_REGEX = re.compile(r"(INC\d{7,})", re.IGNORECASE)
_INC_PLACEHOLDER_HINTS = (
    "e.g.",
    "e.g ",
    "eg.",
    "example",
    "such as",
    "for example",
    "placeholder",
    "<digits>",
    "INC<digits>",
)

# Generic ticket ID patterns (ServiceNow, JIRA, Salesforce, etc.)
_TICKET_ID_PATTERNS = [
    re.compile(r"\b(INC\d{5,})\b", re.IGNORECASE),      # ServiceNow incident
    re.compile(r"\b(CHG\d{5,})\b", re.IGNORECASE),      # ServiceNow change
    re.compile(r"\b(PRB\d{5,})\b", re.IGNORECASE),      # ServiceNow problem
    re.compile(r"\b(RITM\d{5,})\b", re.IGNORECASE),     # ServiceNow request item
    re.compile(r"\b([A-Z]{2,10}-\d{1,8})\b"),           # JIRA: PROJ-123
    re.compile(r"\b(CASE\d{5,})\b", re.IGNORECASE),     # Salesforce case
]

# Matches `Context: key=value` or `Context: key=value, key2=value2`
_CONTEXT_LINE_RE = re.compile(
    r"Context:.*?\b(?:incident|ticket|ticket_id|case|issue)\s*=\s*([^\s,.\)]+)",
    re.IGNORECASE,
)


def _extract_ticket_id_from_context_line(text: str) -> str:
    """Extract a ticket/reference ID from a structured `Context:` line.

    The execution service injects lines like:
        Context: incident=INC0010001.
        Context: ticket=PROJ-456.

    This function parses them regardless of the ID format.
    """
    if not text:
        return ""
    m = _CONTEXT_LINE_RE.search(text)
    if m:
        value = m.group(1).strip().rstrip(".")
        # Validate it looks like a real ID (not a placeholder)
        if value and not any(h in value.lower() for h in ("example", "xxx", "<")):
            return value
    return ""


def _extract_any_ticket_id_from_text(text: str) -> str:
    """Extract any ticket-like ID from text using broad patterns.

    Supports ServiceNow (INC/CHG/PRB/RITM), JIRA (PROJ-123),
    Salesforce (CASE), and other common ITSM formats.
    Skips example/placeholder mentions.
    """
    if not text:
        return ""
    for pattern in _TICKET_ID_PATTERNS:
        for match in pattern.finditer(text):
            start = match.start()
            prefix = text[max(0, start - 32):start].lower()
            if any(hint in prefix for hint in _INC_PLACEHOLDER_HINTS):
                continue
            return match.group(1).upper()
    return ""


def _extract_incident_number_from_text(text: str) -> str:
    """Return the first incident number in *text* that is NOT an example.

    The synthesised step prompt and previous-step output may contain
    instructional placeholders like ``"e.g. INC0012345"``. Treating those
    as the user-supplied incident number causes ServiceNow lookups to
    fail with ``"Incident INC0012345 not found"`` even when the user
    provided a valid number such as ``INC0010001``. We therefore skip
    any match whose preceding ~32 characters contain a placeholder hint.
    """
    if not text:
        return ""
    for match in _INC_REGEX.finditer(text):
        start = match.start()
        prefix = text[max(0, start - 32) : start].lower()
        if any(hint in prefix for hint in _INC_PLACEHOLDER_HINTS):
            continue
        return match.group(1).upper()
    return ""


def _get_ticket_from_previous(previous_results: dict) -> dict[str, Any]:
    """Extract ticket details from previous step results.

    Looks for a dict carrying canonical ServiceNow ticket fields
    (``number`` + ``short_description``) at any of the following
    locations on each previous-step value:

      * top level
      * ``output_data``
      * ``data``
      * ``incident`` (the shape returned by
        ``ticket_retriever.get_incident_with_context``)
      * ``output_data.incident`` / ``data.incident``
    """

    def _looks_like_ticket(d: Any) -> bool:
        return (
            isinstance(d, dict)
            and "number" in d
            and ("short_description" in d or "description" in d)
        )

    for _key, value in previous_results.items():
        if not isinstance(value, dict):
            continue
        # Direct ticket result (from MCP step)
        if _looks_like_ticket(value):
            return value
        # Nested in output_data / data
        for container_key in ("output_data", "data"):
            container = value.get(container_key)
            if not isinstance(container, dict):
                continue
            if _looks_like_ticket(container):
                return container
            # Nested incident object inside output_data / data
            nested = container.get("incident")
            if _looks_like_ticket(nested):
                return nested
        # Top-level ``incident`` container
        nested = value.get("incident")
        if _looks_like_ticket(nested):
            return nested
    return {}


def _get_from_previous(previous_results: dict, key: str, step_hint: str) -> dict[str, Any]:
    """Get a specific result from previous steps by key or step name hint.

    Looks at multiple nesting levels (top-level, ``output_data``, ``data``)
    to handle both flat and nested upstream payload shapes.
    """
    for step_key, value in previous_results.items():
        if not isinstance(value, dict):
            continue
        # Step-name hint match (e.g. "search_enterprise" → step_id contains it)
        if step_hint and step_hint.lower() in step_key.lower():
            return value
        # Top-level key
        if key in value:
            return value
        # Nested in output_data / data
        for container_key in ("output_data", "data"):
            container = value.get(container_key)
            if isinstance(container, dict) and key in container:
                return container
    return {}


def _extract_keywords(ticket_details: dict, previous_results: dict) -> list[str]:
    """Extract search keywords from ticket and analysis context."""
    keywords = []
    desc = ticket_details.get("short_description", "")
    if desc:
        # Simple keyword extraction: take significant words
        words = desc.split()
        keywords.extend([w for w in words if len(w) > 4 and w.isalpha()][:5])

    # Add keywords from fix pattern analysis
    for key, value in previous_results.items():
        if isinstance(value, dict) and "affected_areas" in str(value):
            areas = value.get("affected_areas", [])
            if isinstance(areas, list):
                keywords.extend(areas[:3])

    return keywords[:8] if keywords else ["error", "fix", "bug"]


def _parse_file_changes(fix_plan: Any) -> list[dict[str, Any]]:
    """Parse file changes from a fix plan (LLM-generated text or structured data).

    Handles three shapes:
      1. Already-structured dict with ``files_to_modify`` / ``files_to_create``
         (or common alternative key names).
      2. Wrapper dict ``{"plan": "<LLM JSON string>", ...}`` produced by
         ``FixPlanner.generate_fix_plan`` — descend into the ``plan`` field.
      3. Raw LLM string with ``json`` fences, bare JSON, or JSON embedded in prose.
    """
    if isinstance(fix_plan, dict):
        # Direct structured plan — accept many key name variants
        _MODIFY_KEYS = ("files_to_modify", "modifications", "changes", "file_changes", "modified_files")
        _CREATE_KEYS = ("files_to_create", "new_files", "created_files", "additions")

        modify_list: list = []
        create_list: list = []
        for k in _MODIFY_KEYS:
            if k in fix_plan and isinstance(fix_plan[k], list):
                modify_list = fix_plan[k]
                break
        for k in _CREATE_KEYS:
            if k in fix_plan and isinstance(fix_plan[k], list):
                create_list = fix_plan[k]
                break

        if modify_list or create_list:
            changes = []
            for item in modify_list:
                if not isinstance(item, dict):
                    continue
                content = (
                    item.get("after_snippet")
                    or item.get("content")
                    or item.get("new_content")
                    or item.get("updated_content")
                    or item.get("code")
                    or ""
                )
                before_content = (
                    item.get("before_snippet")
                    or item.get("original_content")
                    or item.get("old_content")
                    or ""
                )
                change_entry: dict[str, Any] = {
                    "path": item.get("path") or item.get("file_path") or item.get("file") or "",
                    "content": content,
                    "change_type": item.get("change_type", "modify"),
                    "description": item.get("description") or item.get("reason") or "Fix applied",
                }
                if before_content:
                    change_entry["before_content"] = before_content
                changes.append(change_entry)
            for item in create_list:
                if not isinstance(item, dict):
                    continue
                content = (
                    item.get("content")
                    or item.get("content_summary")
                    or item.get("code")
                    or ""
                )
                changes.append({
                    "path": item.get("path") or item.get("file_path") or item.get("file") or "",
                    "content": content,
                    "change_type": "create",
                    "description": item.get("description") or "New file",
                })
            if changes:
                return changes

        # Wrapper dict from generate_fix_plan() — recurse into the inner plan
        for inner_key in ("plan", "fix_plan", "data", "result"):
            inner = fix_plan.get(inner_key)
            if inner and not isinstance(inner, type(fix_plan)):
                # Avoid infinite recursion on nested-dict cycles.
                parsed = _parse_file_changes(inner)
                if parsed:
                    return parsed
            elif isinstance(inner, dict) and inner is not fix_plan:
                parsed = _parse_file_changes(inner)
                if parsed:
                    return parsed

    # If it's a string (LLM response), try to extract JSON
    if isinstance(fix_plan, str):
        import re

        # 1. ```json ... ``` fence — extract content between fences, then
        #    use brace-balanced extraction on it (avoids non-greedy truncation)
        # First try: strip fence markers manually if the string starts with them
        stripped_plan = fix_plan.strip()
        if stripped_plan.startswith("```"):
            # Remove opening fence line
            first_newline = stripped_plan.find("\n")
            if first_newline != -1:
                inner = stripped_plan[first_newline + 1:]
                # Remove closing fence if present
                if inner.rstrip().endswith("```"):
                    inner = inner.rstrip()[:-3].rstrip()
                if inner.strip().startswith("{"):
                    try:
                        return _parse_file_changes(json.loads(inner.strip()))
                    except (json.JSONDecodeError, ValueError):
                        # Repair invalid escapes, literal newlines, trailing commas
                        try:
                            repaired = _strip_trailing_commas(
                                _repair_json_newlines(inner.strip())
                            )
                            return _parse_file_changes(json.loads(repaired))
                        except (json.JSONDecodeError, ValueError):
                            # Last resort: truncated JSON
                            try:
                                closed = _close_truncated_json(repaired)
                                return _parse_file_changes(json.loads(closed))
                            except (json.JSONDecodeError, ValueError):
                                pass

        # 2. Bare JSON object — find first '{' and brace-balance
        start = fix_plan.find("{")
        if start != -1:
            depth = 0
            in_string = False
            escape = False
            end = -1
            for i in range(start, len(fix_plan)):
                ch = fix_plan[i]
                if in_string:
                    if escape:
                        escape = False
                    elif ch == "\\":
                        escape = True
                    elif ch == '"':
                        in_string = False
                    continue
                if ch == '"':
                    in_string = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        end = i + 1
                        break
            if end != -1:
                raw_json = fix_plan[start:end]
                try:
                    return _parse_file_changes(json.loads(raw_json))
                except (json.JSONDecodeError, ValueError):
                    # Repair invalid escapes, literal newlines, trailing commas
                    try:
                        repaired = _strip_trailing_commas(
                            _repair_json_newlines(raw_json)
                        )
                        return _parse_file_changes(json.loads(repaired))
                    except (json.JSONDecodeError, ValueError):
                        # Last resort: truncated JSON
                        try:
                            closed = _close_truncated_json(repaired)
                            return _parse_file_changes(json.loads(closed))
                        except (json.JSONDecodeError, ValueError):
                            pass

    return []


async def _extract_changes_via_llm(
    plan_text: str,
    repo_url: str,
    branch: str,
    ticket_number: str,
    *,
    relevant_files: list | None = None,
    file_tree: list | None = None,
) -> list[dict[str, Any]]:
    """Use the LLM to convert a raw fix plan into structured file changes.

    When _parse_file_changes cannot extract structured JSON from the LLM's
    plan text (e.g. the plan is in prose or uses non-standard formatting),
    this function asks the LLM to produce a clean JSON array of changes.
    """
    import httpx
    from app.config import settings

    # Build a file list section so the LLM knows what actually exists in the repo
    file_list_section = ""
    if relevant_files:
        paths = [f.get("file_path") or f.get("path", "") for f in relevant_files if isinstance(f, dict)]
        if paths:
            file_list_section = "\n--- ACTUAL FILES IN REPOSITORY ---\n" + "\n".join(paths[:50]) + "\n"
    elif file_tree:
        tree_items = file_tree if isinstance(file_tree, list) else []
        if tree_items:
            file_list_section = "\n--- ACTUAL FILES IN REPOSITORY ---\n" + "\n".join(str(p) for p in tree_items[:50]) + "\n"

    prompt = f"""You are a code implementation assistant. Below is a fix plan for incident {ticket_number}.
Your job is to extract ALL concrete file changes from this plan and return them as a JSON array.

IMPORTANT:
- Return ONLY valid JSON — no markdown fences, no explanation.
- Each item must have: path, change_type, description, before_content (for modify), content (the new/modified code).
- For "modify" changes: include the EXACT before_content (original code that will be replaced) and content (the replacement code).
- For "create" changes: include the full file content in the "content" field.
- **CRITICAL**: Use the EXACT file paths mentioned in the fix plan. Do NOT substitute them with other paths from the repository.
- If the plan specifies a path that does not exist in the repository, use change_type "create" to create it.
- Only use paths from the repository file list below if the plan explicitly references them.
- Include ALL changes mentioned in the plan, not just one.
{file_list_section}
Expected format:
[
  {{
    "path": "src/example.py",
    "change_type": "modify",
    "description": "Add chunked processing to prevent memory overflow",
    "before_content": "def process_data(data):\\n    results = transform(data)\\n    return results",
    "content": "def process_data(data, chunk_size=1000):\\n    results = []\\n    for i in range(0, len(data), chunk_size):\\n        chunk = data[i:i+chunk_size]\\n        results.extend(transform(chunk))\\n    return results"
  }},
  {{
    "path": "tests/test_process.py",
    "change_type": "create",
    "description": "Add test for chunked processing",
    "content": "import pytest\\n\\ndef test_chunked_processing():\\n    ..."
  }}
]

--- FIX PLAN ---
{plan_text[:14000]}
"""

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{settings.llm_api_url.rstrip('/')}/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.llm_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.llm_model,
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "You are a precise code extraction assistant. "
                                "Return ONLY a JSON array of file changes. No prose, no fences."
                            ),
                        },
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.1,
                    "max_tokens": 16384,
                },
            )
            response.raise_for_status()
            data = response.json()
            llm_output = data["choices"][0]["message"]["content"].strip()

            # Strip markdown fences if LLM added them anyway
            if llm_output.startswith("```"):
                llm_output = re.sub(r"^```(?:json)?\s*\n?", "", llm_output)
                llm_output = re.sub(r"\n?\s*```$", "", llm_output)

            try:
                changes = json.loads(llm_output)
            except json.JSONDecodeError:
                # LLM may have put literal newlines in JSON strings — attempt repair
                # Replace unescaped newlines inside string values
                repaired = llm_output.replace("\r\n", "\n")
                # Simple heuristic: within JSON strings, replace literal newlines
                lines = repaired.split("\n")
                fixed_lines = []
                in_str = False
                for line in lines:
                    quote_count = line.count('"') - line.count('\\"')
                    if in_str:
                        # continuation of a string value — prepend \\n
                        fixed_lines[-1] += "\\n" + line
                    else:
                        fixed_lines.append(line)
                    if quote_count % 2 == 1:
                        in_str = not in_str
                repaired = "\n".join(fixed_lines)
                try:
                    changes = json.loads(repaired)
                except json.JSONDecodeError:
                    # If still broken, try extracting just the array portion
                    arr_start = llm_output.find("[")
                    arr_end = llm_output.rfind("]")
                    if arr_start != -1 and arr_end > arr_start:
                        try:
                            changes = json.loads(llm_output[arr_start:arr_end + 1])
                        except json.JSONDecodeError:
                            raise
                    else:
                        raise
            if isinstance(changes, list) and changes:
                # Validate minimal structure
                valid_changes = []
                for c in changes:
                    if isinstance(c, dict) and c.get("path") and (c.get("content") or c.get("change_type") == "delete"):
                        valid_changes.append({
                            "path": c["path"],
                            "content": c.get("content", ""),
                            "before_content": c.get("before_content", ""),
                            "change_type": c.get("change_type", "modify"),
                            "description": c.get("description", "Apply fix"),
                        })
                if valid_changes:
                    logger.info(
                        "[ApplyFix] LLM extracted %d file changes from raw plan",
                        len(valid_changes),
                    )
                    return valid_changes

            logger.warning("[ApplyFix] LLM returned no valid file changes: %s", llm_output[:200])
            return []

    except Exception as e:
        logger.error("[ApplyFix] LLM extraction failed: %s", e, exc_info=True)
        return []


# Characters that are valid JSON escape targets after a backslash.
_VALID_JSON_ESCAPES = frozenset('"\\\\/bfnrtu')


def _repair_json_newlines(text: str) -> str:
    """Repair common LLM JSON issues inside string values.

    Handles:
      * Literal newlines / tabs / CRs → escaped equivalents
      * Invalid escape sequences (``\\s``, ``\\d``, ``\\.``, etc.)
        → doubled backslash so ``json.loads`` accepts them.

    LLMs frequently emit JSON where string values contain raw newlines
    or backslash-letter sequences that are not valid JSON escapes
    (common in regex patterns and file paths inside code snippets).
    Standard ``json.loads`` rejects both.  This function walks the
    text character-by-character and fixes them in-place.
    """
    out: list[str] = []
    in_string = False
    escape = False
    for ch in text:
        if in_string:
            if escape:
                # We just saw a backslash.  Check whether this char
                # is a *valid* JSON escape target.
                if ch not in _VALID_JSON_ESCAPES:
                    # Invalid escape like \s, \d, \. — double the
                    # backslash so json.loads sees it as a literal "\\".
                    out.append("\\")
                out.append(ch)
                escape = False
                continue
            if ch == "\\":
                out.append(ch)
                escape = True
                continue
            if ch == '"':
                in_string = False
                out.append(ch)
                continue
            if ch == "\n":
                out.append("\\n")
                continue
            if ch == "\r":
                continue  # drop bare CR
            if ch == "\t":
                out.append("\\t")
                continue
            out.append(ch)
        else:
            if ch == '"':
                in_string = True
            out.append(ch)
    return "".join(out)


def _strip_trailing_commas(text: str) -> str:
    """Remove trailing commas before ``]`` or ``}`` in JSON text.

    This is a regex-based best-effort fix for a very common LLM JSON
    issue.  It is applied *after* ``_repair_json_newlines`` so that
    string values are already properly escaped.
    """
    import re
    return re.sub(r",\s*([}\]])", r"\1", text)


def _close_truncated_json(text: str) -> str:
    """Attempt to close truncated JSON by appending missing brackets/braces.

    LLMs may run out of tokens mid-JSON, leaving unclosed structures.
    Walk the text to determine the nesting stack and close it.
    Truncated trailing content (incomplete key/value) is trimmed back
    to the last complete element.
    """
    import re

    stripped = text.rstrip()
    # Quick check: if it already ends with } or ] and parses, skip
    if stripped and stripped[-1] in ('}', ']'):
        try:
            json.loads(stripped)
            return stripped
        except (json.JSONDecodeError, ValueError):
            pass

    # Walk to determine nesting stack
    stack: list[str] = []
    in_string = False
    escape = False
    last_complete_pos = 0
    for i, ch in enumerate(stripped):
        if in_string:
            if escape:
                escape = False
            elif ch == '\\':
                escape = True
            elif ch == '"':
                in_string = False
                last_complete_pos = i + 1
            continue
        if ch == '"':
            in_string = True
        elif ch == '{':
            stack.append('}')
        elif ch == '[':
            stack.append(']')
        elif ch in ('}', ']'):
            if stack:
                stack.pop()
            last_complete_pos = i + 1
        elif ch == ',':
            last_complete_pos = i

    if not stack:
        return stripped  # already balanced

    # Trim back to last complete element and strip trailing comma
    base = stripped[:last_complete_pos].rstrip().rstrip(',')
    # Close all open structures
    closing = "".join(reversed(stack))
    return base + closing


def _coerce_plan_to_dict(fix_plan: Any) -> dict[str, Any]:
    """Extract the structured plan dict from various wrapper shapes.

    Handles:
      * already-structured dict with ``files_to_modify`` / ``summary``
      * wrapper ``{"plan": "<LLM JSON string>", ...}`` from
        ``FixPlanner.generate_fix_plan``
      * A2A artifact wrapper ``{"artifacts": [...], "status": ...}``
      * raw LLM string (``json`` fence or bare JSON anywhere in the text)
    """
    if isinstance(fix_plan, dict):
        if any(
            k in fix_plan
            for k in ("files_to_modify", "files_to_create", "pr_title", "summary")
        ):
            return fix_plan
        for inner_key in ("plan", "fix_plan", "data", "result"):
            inner = fix_plan.get(inner_key)
            if inner and inner is not fix_plan:
                parsed = _coerce_plan_to_dict(inner)
                if parsed:
                    return parsed
        # ── A2A artifact wrapper: {"artifacts": [...], "status": ...} ──
        for artifact in fix_plan.get("artifacts") or []:
            if not isinstance(artifact, dict):
                continue
            for part in artifact.get("parts") or []:
                if not isinstance(part, dict):
                    continue
                if (part.get("kind") or part.get("type")) == "data":
                    inner_data = part.get("data", {})
                    if isinstance(inner_data, dict):
                        parsed = _coerce_plan_to_dict(inner_data)
                        if parsed:
                            return parsed
                elif (part.get("kind") or part.get("type")) == "text":
                    inner_text = part.get("text", "")
                    if inner_text and isinstance(inner_text, str):
                        parsed = _coerce_plan_to_dict(inner_text)
                        if parsed:
                            return parsed

    if isinstance(fix_plan, str):
        import re

        # Strip ```json ... ``` fences first — use GREEDY match (.*) to
        # capture the FULL JSON block, not just the first {…} pair.
        stripped = fix_plan.strip()
        if stripped.startswith("```"):
            first_nl = stripped.find("\n")
            if first_nl != -1:
                inner = stripped[first_nl + 1:]
                if inner.rstrip().endswith("```"):
                    inner = inner.rstrip()[:-3].rstrip()
                if inner.strip().startswith("{"):
                    try:
                        return _coerce_plan_to_dict(json.loads(inner.strip()))
                    except (json.JSONDecodeError, ValueError) as _e1:
                        # LLM sometimes puts literal newlines / invalid
                        # escapes inside JSON string values — attempt repair.
                        try:
                            repaired = _repair_json_newlines(inner.strip())
                            repaired = _strip_trailing_commas(repaired)
                            return _coerce_plan_to_dict(json.loads(repaired))
                        except (json.JSONDecodeError, ValueError) as _e2:
                            # Last resort: JSON may be truncated (token limit)
                            try:
                                closed = _close_truncated_json(repaired)
                                return _coerce_plan_to_dict(json.loads(closed))
                            except (json.JSONDecodeError, ValueError) as _e3:
                                logger.warning(
                                    "[CoercePlan] Fence-stripped JSON failed to parse "
                                    "(len=%d, err=%s, first 200 chars=%r)",
                                    len(inner.strip()),
                                    _e3,
                                    inner.strip()[:200],
                                )

        # Brace-balance: try EVERY `{` position until one yields valid JSON
        # that contains plan-like keys.  Earlier versions only tried the
        # first `{`, which failed when the LLM text had prose like
        # "{incident}" or "{INC0010001}" before the real JSON block.
        search_from = 0
        while True:
            start = fix_plan.find("{", search_from)
            if start == -1:
                break
            depth = 0
            in_string = False
            escape = False
            end = -1
            for i in range(start, len(fix_plan)):
                ch = fix_plan[i]
                if in_string:
                    if escape:
                        escape = False
                    elif ch == "\\":
                        escape = True
                    elif ch == '"':
                        in_string = False
                    continue
                if ch == '"':
                    in_string = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        end = i + 1
                        break
            if end == -1:
                # Unclosed brace — JSON may be truncated.  Try repairing
                # everything from `start` to end-of-string.
                try:
                    fragment = fix_plan[start:]
                    repaired = _strip_trailing_commas(
                        _repair_json_newlines(fragment)
                    )
                    closed = _close_truncated_json(repaired)
                    candidate = json.loads(closed)
                    if isinstance(candidate, dict):
                        parsed = _coerce_plan_to_dict(candidate)
                        if parsed:
                            return parsed
                except (json.JSONDecodeError, ValueError):
                    pass
                break  # no more valid JSON possible
            try:
                candidate = json.loads(fix_plan[start:end])
                if isinstance(candidate, dict):
                    parsed = _coerce_plan_to_dict(candidate)
                    if parsed:
                        return parsed
            except (json.JSONDecodeError, ValueError):
                # Attempt repair for literal newlines / invalid escapes
                try:
                    repaired = _strip_trailing_commas(
                        _repair_json_newlines(fix_plan[start:end])
                    )
                    candidate = json.loads(repaired)
                    if isinstance(candidate, dict):
                        parsed = _coerce_plan_to_dict(candidate)
                        if parsed:
                            return parsed
                except (json.JSONDecodeError, ValueError):
                    pass
            # Move past this failed `{...}` and try the next `{`
            search_from = end

    return {}


_RISK_BADGE = {"low": "🟢 Low", "medium": "🟡 Medium", "high": "🔴 High"}


def _summarise_fix_plan_markdown(
    fix_plan_wrapper: Any,
    ticket_details: dict[str, Any] | None = None,
    *,
    pre_resolved: dict[str, Any] | None = None,
) -> str:
    """Render a short fix plan summary for HITL approval.

    Kept deliberately brief so the form doesn't get cut off.

    Args:
        pre_resolved: If the caller already has the structured plan dict
            (with ``files_to_modify``, ``summary``, etc.), pass it here
            to skip re-parsing.
    """
    structured = pre_resolved or _coerce_plan_to_dict(fix_plan_wrapper)

    # ── Regex fallback: if structured is still empty, count files and
    # extract summary directly from the raw LLM text.
    if not structured:
        raw_text = ""
        if isinstance(fix_plan_wrapper, dict):
            raw_text = str(fix_plan_wrapper.get("plan") or "")
        elif isinstance(fix_plan_wrapper, str):
            raw_text = fix_plan_wrapper
        if raw_text:
            file_paths = re.findall(r'"path"\s*:\s*"([^"]+)"', raw_text)
            summary_match = re.search(
                r'"summary"\s*:\s*"((?:[^"\\]|\\.)*)"', raw_text
            )
            risk_match = re.search(
                r'"estimated_risk"\s*:\s*"([^"]+)"', raw_text
            )
            if file_paths or summary_match:
                structured = {
                    "summary": summary_match.group(1) if summary_match else "",
                    "estimated_risk": risk_match.group(1) if risk_match else "medium",
                    "files_to_modify": [{"path": p} for p in file_paths],
                }
                logger.info(
                    "[FixPlanSummary] Regex fallback extracted %d files, summary=%s",
                    len(file_paths),
                    bool(summary_match),
                )

    wrapper = fix_plan_wrapper if isinstance(fix_plan_wrapper, dict) else {}
    ticket_no = (
        (ticket_details or {}).get("number")
        or wrapper.get("ticket_number")
        or "N/A"
    )

    summary = structured.get("summary") or structured.get("pr_description") or "Apply code fix"
    files_modify = structured.get("files_to_modify") or []
    files_create = structured.get("files_to_create") or []
    risk_raw = (structured.get("estimated_risk") or "medium").lower()

    total = len(files_modify) + len(files_create)

    lines: list[str] = []
    lines.append(f"## Fix Plan — {ticket_no}")
    lines.append(f"**Summary:** {summary[:200]}")
    lines.append(f"**Files:** {total} | **Risk:** {risk_raw}")

    # Show up to 5 file paths
    if files_modify or files_create:
        shown = 0
        for f in files_modify[:4]:
            if isinstance(f, dict):
                lines.append(f"- `{f.get('path', '?')}` (modify)")
                shown += 1
        for f in files_create[:max(0, 5 - shown)]:
            if isinstance(f, dict):
                lines.append(f"- `{f.get('path', '?')}` (create)")

    lines.append("")
    lines.append("Reply **yes** to apply or **no** to cancel.")

    return "\n".join(lines)


def _strip_html(text: str) -> str:
    """Remove HTML tags and collapse whitespace from ServiceNow rich-text fields."""
    if not text:
        return ""
    # Remove HTML tags
    clean = re.sub(r"<[^>]+>", " ", text)
    # Collapse multiple spaces/newlines
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean


def _format_incident_response(incident: dict[str, Any]) -> str:
    """Format incident details as readable text."""
    return (
        f"**{incident.get('number', 'N/A')}** — {_strip_html(incident.get('short_description', 'No description'))}\n\n"
        f"**State:** {incident.get('state', 'N/A')}\n"
        f"**Priority:** {incident.get('priority', 'N/A')}\n"
        f"**Category:** {incident.get('category', 'N/A')}\n"
        f"**Assignment Group:** {incident.get('assignment_group', 'N/A')}\n"
        f"**Assigned To:** {incident.get('assigned_to', 'Unassigned')}\n"
        f"**Opened:** {incident.get('opened_at', 'N/A')}\n"
        f"**Updated:** {incident.get('sys_updated_on', 'N/A')}\n\n"
        f"**Description:**\n{_strip_html(incident.get('description', 'N/A'))[:1000]}"
    )


def _format_incident_with_context_response(result: dict[str, Any]) -> str:
    """Format incident + related knowledge sources as readable text."""
    incident = result.get("incident", {})
    kb_articles = result.get("related_kb_articles", [])
    similar_incidents = result.get("similar_incidents", [])
    related_problems = result.get("related_problems", [])
    summary = result.get("context_summary", {})

    lines = [_format_incident_response(incident)]

    # KB Articles
    lines.append(f"\n\n---\n**Related Knowledge Articles ({len(kb_articles)})**")
    if kb_articles:
        for i, article in enumerate(kb_articles[:5]):
            lines.append(
                f"\n  [{i+1}] **{article.get('number', 'N/A')}** — {_strip_html(article.get('short_description', ''))[:100]}"
            )
            text_preview = _strip_html(article.get("text", ""))[:200]
            if text_preview:
                lines.append(f"      {text_preview}")
    else:
        lines.append("\n  No related KB articles found.")

    # Similar Resolved Incidents
    lines.append(f"\n\n**Similar Resolved Incidents ({len(similar_incidents)})**")
    if similar_incidents:
        for i, inc in enumerate(similar_incidents[:5]):
            lines.append(
                f"\n  [{i+1}] **{inc.get('number', 'N/A')}** | P{inc.get('priority', '?')} — {_strip_html(inc.get('short_description', ''))[:80]}"
            )
            close_notes = _strip_html(inc.get("close_notes") or "") or "N/A"
            lines.append(f"      Close Code: {inc.get('close_code', 'N/A')}")
            lines.append(f"      Resolution: {close_notes[:200]}")
    else:
        lines.append("\n  No similar resolved incidents found.")

    # Problem Records
    lines.append(f"\n\n**Related Problem Records ({len(related_problems)})**")
    if related_problems:
        for i, p in enumerate(related_problems[:5]):
            lines.append(
                f"\n  [{i+1}] **{p.get('number', 'N/A')}** | {p.get('state', '')} — {_strip_html(p.get('short_description', ''))[:80]}"
            )
            fix_notes = _strip_html(p.get("fix_notes") or "") or "N/A"
            workaround = _strip_html(p.get("workaround") or "") or "N/A"
            lines.append(f"      Fix Notes: {fix_notes[:200]}")
            if workaround != "N/A":
                lines.append(f"      Workaround: {workaround[:200]}")
    else:
        lines.append("\n  No related problem records found.")

    return "\n".join(lines)


def _format_comments_response(result: dict[str, Any]) -> str:
    """Format incident comments/work notes as readable text."""
    comments = result.get("comments", [])
    incident_number = result.get("incident_number", "N/A")
    if not comments:
        return f"No comments or work notes found for {incident_number}."

    lines = [f"Work notes and comments for **{incident_number}** ({result.get('total_entries', 0)} entries):\n"]
    for entry in comments[:15]:
        entry_type = entry.get("element", "comment")
        created = entry.get("sys_created_on", "")
        created_by = entry.get("sys_created_by", "")
        value = _strip_html(entry.get("value", ""))[:500]
        lines.append(f"- [{entry_type}] {created} by {created_by}:\n  {value}\n")

    return "\n".join(lines)


def _format_similar_tickets_response(result: dict[str, Any]) -> str:
    """Format similar tickets result as readable text."""
    tickets = result.get("similar_tickets", [])
    if not tickets:
        return f"No similar tickets found for {result.get('source_ticket', 'this incident')}."

    lines = [f"Found {len(tickets)} similar tickets:\n"]
    for t in tickets[:5]:
        lines.append(
            f"**{t['ticket_id']}** (Score: {t.get('similarity_score', 0):.2f})\n"
            f"  Summary: {t.get('summary', 'N/A')[:150]}\n"
            f"  Resolution: {t.get('resolution', 'N/A')[:150]}\n"
        )

    patterns = result.get("resolution_patterns", {})
    if patterns.get("fix_types"):
        lines.append(f"\nCommon fix types: {', '.join(patterns['fix_types'])}")

    return "\n".join(lines)


def _format_code_analysis_response(result: dict[str, Any]) -> str:
    """Format code analysis result as readable text."""
    if result.get("error"):
        return f"Code analysis failed: {result['error']}"

    lines = [
        f"Repository: {result.get('repository', 'N/A')}",
        f"Branch: {result.get('branch', 'N/A')}",
        f"Languages: {result.get('languages', {})}",
        f"Total files: {result.get('total_files', 0)}",
    ]

    relevant = result.get("relevant_files", [])
    if relevant:
        lines.append(f"\nRelevant files ({len(relevant)}):")
        for f in relevant[:10]:
            lines.append(f"  - {f.get('file_path', f.get('path', 'unknown'))}")

    return "\n".join(lines)


# ─── Main ─────────────────────────────────────────────────────────────────────


if __name__ == "__main__":
    logger.info(f"Starting ITSM A2A Orchestrator Agent on port {settings.agent_port}")
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.agent_port,
        workers=settings.uvicorn_workers,
        reload=False,
    )

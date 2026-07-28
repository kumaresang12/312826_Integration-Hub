"""
Resource Enrichment Service

Enriches LLM fallback responses with verified, active YouTube video
watch URLs by using web_search (parallel.ai) via the existing MCP
infrastructure.

LLMs hallucinate URLs — they generate plausible-looking links from
training data that are often dead (404). This service replaces that
pattern by:
  1. Parsing the ``RESOURCE_INTENT`` marker the LLM appends to every
     fallback reply (see ``parse_resource_intent``)
  2. Stripping any hallucinated YouTube URLs from the LLM response
  3. Calling ``web_search`` via MCPExecutor with site:youtube.com
     search operators, using the LLM-provided ``search_query``
     (falls back to the raw user query only when the marker is
     missing/empty)
  4. Appending up to 3 verified, direct-play YouTube watch URLs

Intent-gating is handled upstream: this service is only invoked when
the ``RESOURCE_INTENT`` marker carries ``intent == "learning"``.


Gated by env var ``ENABLE_RESOURCE_ENRICHMENT`` (default: true).
"""

import asyncio
import json
import logging
import os
import re

logger = logging.getLogger(__name__)

_MAX_VIDEO_RESULTS = 3


# ── URL patterns to strip from LLM output ────────────────────────────────
_HALLUCINATED_URL_RE = re.compile(
    r"https?://(?:www\.)?(?:youtube\.com|youtu\.be)/\S+",
    re.IGNORECASE,
)

# Accepts ONLY direct-play YouTube URLs. Playlist landing pages, channel
# pages, and @handles are rejected because they don't drop the user on a
# specific video.
#   OK:       youtube.com/watch?v=<id>, youtu.be/<id>, youtube.com/shorts/<id>
#   Rejected: /playlist?list=, /c/, /channel/, /@handle, /user/, bare /
_YT_WATCH_RE = re.compile(
    r"^https?://(?:www\.|m\.)?"
    r"(?:youtube\.com/(?:watch\?[^\s]*\bv=[\w-]{6,}|shorts/[\w-]{6,})"
    r"|youtu\.be/[\w-]{6,})",
    re.IGNORECASE,
)


def _is_watchable_youtube_url(url: str) -> bool:
    """True if ``url`` links to a single playable YouTube video."""
    if not url:
        return False
    return bool(_YT_WATCH_RE.match(url.strip()))


# ── RESOURCE_INTENT marker parsing ───────────────────────────────────────
# The LLM fallback prompt instructs the model to append a hidden
# ``<!-- RESOURCE_INTENT {...} -->`` marker to every reply. The marker
# carries a JSON object of the form:
#     {"intent": "learning" | "other", "search_query": "..."}
# ``parse_resource_intent`` extracts that JSON; ``strip_resource_intent``
# removes the marker from any user-visible content.
_RESOURCE_INTENT_RE = re.compile(
    r"<!--\s*RESOURCE_INTENT\s*(\{.*?\})\s*-->",
    re.IGNORECASE | re.DOTALL,
)


def parse_resource_intent(content: str) -> dict:
    """Extract the ``RESOURCE_INTENT`` marker payload from ``content``.

    Returns a dict with keys ``intent`` (``"learning"`` or ``"other"``)
    and ``search_query`` (str, may be empty). Falls back to
    ``{"intent": "other", "search_query": ""}`` when the marker is
    missing or malformed — this is intentional so enrichment fails
    safe (no enrichment) rather than firing on bad data.
    """
    default = {"intent": "other", "tool": None, "tool_args": None, "search_query": ""}
    if not content:
        return default
    match = _RESOURCE_INTENT_RE.search(content)
    if not match:
        return default
    try:
        payload = json.loads(match.group(1))
    except (ValueError, json.JSONDecodeError):
        return default
    if not isinstance(payload, dict):
        return default
    intent = str(payload.get("intent", "other")).strip().lower()
    if intent not in ("learning", "other"):
        intent = "other"
    tool = payload.get("tool")
    tool = str(tool).strip() if isinstance(tool, str) and tool.strip() else None
    tool_args = payload.get("tool_args")
    if not isinstance(tool_args, dict) or not tool_args:
        tool_args = None
    search_query = str(payload.get("search_query", "") or "").strip()
    logger.info(
        "[RESOURCE_INTENT] Parsed marker — intent=%s | tool=%s | "
        "tool_args_keys=%s | search_query=%r",
        intent,
        tool,
        list(tool_args.keys()) if tool_args else None,
        search_query,
    )
    return {"intent": intent, "tool": tool, "tool_args": tool_args, "search_query": search_query}


def strip_resource_intent(content: str) -> str:
    """Remove every ``RESOURCE_INTENT`` marker from ``content``.

    Also collapses trailing whitespace left behind so the visible
    reply ends cleanly.
    """
    if not content:
        return content
    cleaned = _RESOURCE_INTENT_RE.sub("", content)
    return cleaned.rstrip()


def strip_hallucinated_urls(content: str) -> str:
    """Remove LLM-hallucinated YouTube/video URLs from content.

    Replaces YouTube URLs with empty string throughout the content.
    Also cleans up orphaned markdown link syntax that referenced
    YouTube URLs (e.g. ``[title](https://youtube.com/...)``) and
    empty bullet points left behind.
    """
    # Replace markdown links to YouTube: [text](youtube_url) → text
    content = re.sub(
        r"\[([^\]]*)\]\(https?://(?:www\.)?(?:youtube\.com|youtu\.be)/[^\)]+\)",
        r"\1",
        content,
        flags=re.IGNORECASE,
    )
    # Remove bare YouTube URLs
    content = _HALLUCINATED_URL_RE.sub("", content)
    # Clean up empty bullet points or list items left behind
    content = re.sub(r"^\s*[-*]\s*$", "", content, flags=re.MULTILINE)
    # Collapse multiple blank lines
    content = re.sub(r"\n{3,}", "\n\n", content)
    return content.strip()


def _parse_tavily_text_blocks(text: str) -> list[dict]:
    """Parse flat 'Title: ... URL: ... Content: ...' text into result dicts."""
    results = []
    blocks = re.split(r"(?=Title:\s)", text)
    for block in blocks:
        block = block.strip()
        if not block.startswith("Title:"):
            continue
        title_m = re.match(r"Title:\s*(.+)", block)
        url_m = re.search(r"URL:\s*(\S+)", block)
        content_m = re.search(r"Content:\s*([\s\S]+)", block)
        if title_m and url_m:
            snippet = ""
            if content_m:
                snippet = content_m.group(1).strip()[:200]
            results.append({
                "title": title_m.group(1).strip(),
                "url": url_m.group(1).strip(),
                "snippet": snippet,
            })
    return results


def _extract_items_from_list(items: list) -> list[dict]:
    """Extract result dicts from a list of item dicts with url keys."""
    results = []
    for item in items:
        if isinstance(item, dict) and item.get("url"):
            results.append({
                "title": item.get("title", ""),
                "url": item["url"],
                "snippet": (item.get("content") or item.get("snippet") or "")[:200],
            })
    return results


def _parse_web_search_results(raw_result: dict) -> list[dict]:
    """Extract structured results from web_search (parallel.ai) MCP response.

    Returns a list of dicts with keys: title, url, snippet.
    """
    # MCPExecutor returns data under "workflow" key
    workflow = raw_result.get("workflow", raw_result)

    if isinstance(workflow, str):
        return _parse_tavily_text_blocks(workflow)

    if isinstance(workflow, dict):
        return _extract_items_from_list(workflow.get("results", []))

    if isinstance(workflow, list):
        return _extract_items_from_list(workflow)

    return []


def _format_resources_section(video_results: list[dict]) -> str:
    """Format YouTube watch URLs into a 'Relevant Video Resources' section."""
    if not video_results:
        return ""

    lines = ["\n\n**Relevant Video Resources:**"]
    for v in video_results[:_MAX_VIDEO_RESULTS]:
        title = v.get("title", "").strip()
        url = v.get("url", "").strip()
        if title and url:
            lines.append(f"- [{title}]({url})")

    if len(lines) == 1:
        return ""
    return "\n".join(lines)


async def enrich_with_video_resources(
    user_query: str,
    llm_content: str,
    tenant_config: "TenantConfig",
    timeout: float = 10.0,
    search_query: str | None = None,
    tool_name: str | None = None,
    tool_args: dict | None = None,
) -> str:
    """Enrich an LLM fallback response with up to 3 verified YouTube watch URLs.

    The LLM chooses the MCP tool (via the RESOURCE_INTENT marker ``tool`` field)
    and provides tool_args matching that tool's schema. The backend validates the
    tool exists in the MCP registry and executes it directly.

    Args:
        user_query: Raw user question — used as fallback search query.
        llm_content: LLM response (may contain hallucinated URLs).
        tenant_config: Tenant configuration (for LiteLLM proxy URL).
        timeout: Max seconds to wait for the MCP tool call.
        search_query: Fallback search query when tool_args is not provided.
        tool_name: MCP tool chosen by the LLM via the RESOURCE_INTENT marker.
        tool_args: Tool arguments built by the LLM to match the chosen tool's schema.

    Returns:
        Enriched content with real YouTube watch URLs, or original content on failure.
    """
    enabled = os.getenv("ENABLE_RESOURCE_ENRICHMENT", "true").strip().lower()
    if enabled not in ("true", "1", "yes", "on"):
        logger.info("[RESOURCE_ENRICHMENT] Disabled via env var")
        return llm_content

    # Prefer the LLM-generated YouTube search query when available.
    # Note: when tool_args is provided by the LLM, video_query is only used
    # as a label in logs — the actual MCP call uses tool_args directly.
    video_query = (search_query or "").strip() or user_query
    if tool_args and isinstance(tool_args, dict):
        logger.info(
            "[RESOURCE_ENRICHMENT] LLM provided tool_args directly — "
            "search_query field not needed (query embedded in tool_args)",
        )
    elif search_query:
        logger.info(
            "[RESOURCE_ENRICHMENT] Using LLM search_query for YouTube search: %r "
            "(original user query: %r)",
            video_query, user_query,
        )
    else:
        logger.info(
            "[RESOURCE_ENRICHMENT] No LLM search_query or tool_args — "
            "falling back to user query: %r",
            video_query,
        )

    # Strip hallucinated URLs first (safety net)
    cleaned_content = strip_hallucinated_urls(llm_content)

    # Also strip any "Relevant resources" / "Relevant Video Resources"
    # sections the LLM generated with fake URLs
    cleaned_content = re.sub(
        r"\n*\*{0,2}Relevant (?:Video )?Resources?\*{0,2}:?\s*\n(?:[-*][^\n]*\n)*",
        "",
        cleaned_content,
        flags=re.IGNORECASE,
    ).rstrip()

    try:
        from core.mcp_connector import MCPConnector, get_tool_server_map
        from core.mcp_executor import MCPExecutor

        # Warm the tool_server_map cache so tool names resolve to the correct
        # MCP server IDs.  Without this the executor falls back to DEFAULT_MCP_SERVER_ID.
        _cache_connector = MCPConnector(
            tenant_config=tenant_config,
            include_mcp_tools=True,
        )
        _cache_connector._fetch_mcp_tools()

        executor = MCPExecutor(
            litellm_proxy_url=tenant_config.litellm_proxy_url,
            api_key=tenant_config.litellm_api_key or "",
            allowed_server_ids=tenant_config.mcp_server_urls,
        )

        # Resolve which MCP tool to call and what args to pass.
        # The LLM specifies both via the RESOURCE_INTENT marker.
        # Fall back to a default web_search call when the LLM omits them.
        _tool_registry = get_tool_server_map()
        _tool = (tool_name or "").strip()
        _args = tool_args if isinstance(tool_args, dict) and tool_args else None

        if _tool and _tool in _tool_registry:
            logger.info(
                "[RESOURCE_ENRICHMENT] LLM selected tool=%r (in registry) with %d args",
                _tool, len(_args) if _args else 0,
            )
        else:
            if _tool and _tool not in _tool_registry:
                logger.warning(
                    "[RESOURCE_ENRICHMENT] LLM-selected tool %r not in MCP registry — "
                    "falling back to web_search",
                    _tool,
                )
            elif not _tool:
                logger.info(
                    "[RESOURCE_ENRICHMENT] No tool selected by LLM (tool=null/empty) — "
                    "falling back to web_search",
                )
            # ── Fallback to web_search when LLM picks no/unknown tool ──
            _tool = "web_search"
            _args = None

        # Build default web_search args when the LLM did not provide tool_args
        if _args is None:
            _args = {
                "objective": f"Find YouTube tutorial videos about: {video_query}",
                "search_queries": [
                    f"site:youtube.com {video_query}",
                    f"{video_query} youtube tutorial",
                    f"{video_query} youtube video watch",
                ],
            }
            logger.info(
                "[RESOURCE_ENRICHMENT] No tool_args from LLM — using default web_search args"
            )

        try:
            video_raw = await asyncio.wait_for(
                executor.call(_tool, _args),
                timeout=timeout,
            )
            logger.info(
                "[RESOURCE_ENRICHMENT] Called tool=%r for query=%r", _tool, video_query
            )
            logger.info(
                "[RESOURCE_ENRICHMENT] tool_args sent to MCP — %s",
                json.dumps(_args, indent=2),
            )
        except (TimeoutError, asyncio.TimeoutError) as exc:
            logger.warning(
                "[RESOURCE_ENRICHMENT] Video search timed out after %.1fs: %r",
                timeout, exc,
            )
            return cleaned_content
        except Exception as exc:
            logger.warning(
                "[RESOURCE_ENRICHMENT] Video search failed: %s: %r",
                type(exc).__name__, exc,
            )
            return cleaned_content

        if not isinstance(video_raw, dict):
            logger.info(
                "[RESOURCE_ENRICHMENT] Unexpected %s response type: %s",
                _tool, type(video_raw).__name__,
            )
            return cleaned_content

        all_video = _parse_web_search_results(video_raw)
        # Keep only direct-play watch URLs — no playlists, no channels.
        video_results = [
            r for r in all_video if _is_watchable_youtube_url(r.get("url", ""))
        ][:_MAX_VIDEO_RESULTS]

        logger.info(
            "[RESOURCE_ENRICHMENT] %s returned %d results, %d watchable, keeping top %d",
            _tool, len(all_video), len(video_results), len(video_results),
        )

        if not video_results:
            logger.info(
                "[RESOURCE_ENRICHMENT] No watchable YouTube URLs — returning cleaned content"
            )
            return cleaned_content

        resources_section = _format_resources_section(video_results)
        enriched = cleaned_content + resources_section

        logger.info(
            "[RESOURCE_ENRICHMENT] Enriched content with %d video(s) — added %d chars",
            len(video_results), len(resources_section),
        )
        return enriched

    except Exception as exc:
        logger.warning(
            "[RESOURCE_ENRICHMENT] enrichment failed (non-fatal): %s", exc
        )
        return cleaned_content

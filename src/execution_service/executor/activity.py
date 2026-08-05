"""
Activity - Unit of work for step execution
This is the seam where Temporal will bolt on later (@activity.defn)

TODO - Market Research UMP - Demo (Not product due to scripted flow)
Supports three execution tiers:
- Tier 1: MCP tool execution (market research via tavily_search, creative-brief)
- Tier 2: Direct agent API execution
- Tier 3: LLM fallback via LiteLLM
"""

import asyncio
import base64
import json
import logging
import os
import re
import tempfile

# Import top-level application models
import sys
import time
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any

import requests
import threading

# Thread-local HTTP sessions — each executor thread gets its own Session.
# Connection: close is set on the session so urllib3 never pools/reuses TCP
# connections.  This eliminates the stale-connection RST (errno 104) that
# occurs when an ALB closes an idle keep-alive socket while urllib3 still
# considers it open.  The trade-off is one TCP handshake per agent call,
# which is acceptable given the long per-step timeouts (up to 620 s).
#
# TCPKeepaliveAdapter additionally enables OS-level TCP keepalive probes on
# every socket.  In production (k8s + AWS ALB), the ALB may silently drop
# the TCP connection while the agent is processing (ALB idle timeout fires,
# RST is sent, but NAT/conntrack absorbs the packet before it reaches the
# IH pod socket).  Without keepalive, the IH socket stays ESTABLISHED and
# requests.recv() blocks forever — causing Temporal to hit start_to_close_timeout
# and retry the activity (duplicate agent calls).  With keepalive:
#   • OS sends probe after TCP_KEEPIDLE seconds of silence (30 s)
#   • If no ACK, re-probes every TCP_KEEPINTVL seconds (10 s)
#   • After TCP_KEEPCNT failures (5), OS closes socket → requests raises ConnectionError
# Total detection time: 30 + 5×10 = 80 seconds — vs. hanging until timeout (1820 s).
import socket as _socket

from requests.adapters import HTTPAdapter as _HTTPAdapter


class _TCPKeepaliveAdapter(_HTTPAdapter):
    """HTTPAdapter that enables TCP keepalive on every socket it creates."""

    # Socket options for Linux (k8s pods).  TCP_KEEPIDLE / TCP_KEEPINTVL /
    # TCP_KEEPCNT are Linux-specific; hasattr guards make this safe on other OSes.
    _KEEPALIVE_OPTS = [
        (_socket.SOL_SOCKET, _socket.SO_KEEPALIVE, 1),
        *([(_socket.IPPROTO_TCP, _socket.TCP_KEEPIDLE, 30)]
          if hasattr(_socket, "TCP_KEEPIDLE") else []),
        *([(_socket.IPPROTO_TCP, _socket.TCP_KEEPINTVL, 10)]
          if hasattr(_socket, "TCP_KEEPINTVL") else []),
        *([(_socket.IPPROTO_TCP, _socket.TCP_KEEPCNT, 5)]
          if hasattr(_socket, "TCP_KEEPCNT") else []),
    ]

    def init_poolmanager(self, *args, **kwargs):
        kwargs["socket_options"] = self._KEEPALIVE_OPTS
        super().init_poolmanager(*args, **kwargs)

    def proxy_manager_for(self, proxy, **proxy_kwargs):
        proxy_kwargs["socket_options"] = self._KEEPALIVE_OPTS
        return super().proxy_manager_for(proxy, **proxy_kwargs)


_thread_local = threading.local()


def _get_session() -> requests.Session:
    """Return the per-thread requests.Session, creating it on first use.

    ``Connection: close`` instructs both urllib3 and the remote ALB to
    close the socket after each response, preventing stale-connection
    errors on subsequent requests.

    ``_TCPKeepaliveAdapter`` enables OS-level TCP keepalive probes so that
    silently-dropped connections (ALB idle timeout + k8s NAT absorbing RST)
    are detected within ~80 s instead of hanging until the request timeout.
    """
    if not hasattr(_thread_local, "session"):
        session = requests.Session()
        session.headers.update({"Connection": "close"})
        adapter = _TCPKeepaliveAdapter()
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        _thread_local.session = session
    return _thread_local.session


# Import executor domain models
from .hitl_detector import HITLDetector, HITLScenario
from .marketplace_auth import resolve_agent_auth_headers
from .models import (
    ExecutionStatus,
    StepContext,
    StepEvent,
    StepEventType,
    StepResult,
    AgentProtocol,
)
from .mcp_tool_matcher import MCPToolMatcher, _extract_md_context

# Shared modules (core, models, helpers) live in reinvention_ai_integration_hub
_ih_dir = str(
    Path(__file__).resolve().parent.parent.parent / "reinvention_ai_integration_hub"
)
if _ih_dir not in sys.path:
    sys.path.insert(0, _ih_dir)

from core.mcp_connector import MCPConnector
from core.mcp_executor import MCPExecutor
from models.chat_completion import ChatCompletionRequest, ChatMessage
from models.tenant_config import TenantConfig

logger = logging.getLogger(__name__)


def _serialize_mcp_raw_output(result: Any) -> str:
    """Return MCP tool output as raw JSON/text without markdown formatting."""
    if result is None:
        return ""
    if isinstance(result, str):
        return result
    try:
        return json.dumps(result, ensure_ascii=False, default=str, indent=2)
    except Exception:
        return str(result)


# ======================================================================
# TODO - Market Research UMP - Demo (Not product due to scripted flow)
# Tool role hints for LLM fallback formatting
# ======================================================================
_TOOL_ROLE_HINTS: dict[str, dict[str, str]] = {
    "tavily_search": {
        "role": "market research analyst",
        "format": "Structured research report with findings, sources, and data points in Markdown.",
    },
    "fetch": {
        "role": "content analyst and summarizer",
        "format": "Extracted key content with source attribution in Markdown.",
    },
    "creative-brief": {
        "role": "creative strategist",
        "format": (
            "Structured creative brief with sections: Objective, Target Audience, "
            "Key Messages, Tone & Voice, Deliverables, Success Metrics in Markdown."
        ),
    },
    "generateImageUrl": {
        "role": "visual concept designer",
        "format": "Visual concept description with mood, colors, composition, and style direction in Markdown.",
    },
    "llm_translation": {
        "role": "professional translator and localizer",
        "format": "Translated content with cultural adaptation notes in Markdown.",
    },
    "llm_synthesis": {
        "role": "strategic analyst and report writer",
        "format": "Executive synthesis report with key findings, recommendations, and conclusion in Markdown.",
    },
    "_default": {
        "role": "domain expert",
        "format": "Well-structured Markdown with headers, bullet points, and actionable content.",
    },
}


# ======================================================================
# TODO - Market Research UMP - Demo (Not product due to scripted flow)
# Module-level helper functions for MCP result formatting
# ======================================================================


def _clean_creative_brief_md(raw: str) -> str:
    """
    Extract and format the creative brief sections from Skillz MCP output.

    The Skillz tool returns its skill definition which includes metadata,
    task context, instructions template, and usage notes. We extract just
    the structured brief sections (Brand Positioning, Tagline, etc.) and
    format them as clean markdown matching agent output style.
    """
    import re as _re

    # Find the creative brief sections — they start after "Use markdown formatting."
    marker = "Use markdown formatting."
    marker_idx = raw.find(marker)
    if marker_idx != -1:
        content = raw[marker_idx + len(marker) :].strip()
    else:
        # Fallback: look for the first ### heading
        match = _re.search(r"###\s+\d+\.", raw)
        content = raw[match.start() :].strip() if match else raw

    # Strip trailing noise: "## Rules" section, "## Input", "## Output Structure",
    # usage instructions, HOW TO USE blocks
    for cutoff in [
        "\n## Rules",
        "\n## Input\n",
        "\n## Output Structure\n",
        "\n**Usage:**",
        "\nHOW TO USE",
        "\n**Metadata:**",
    ]:
        cut_idx = content.find(cutoff)
        if cut_idx != -1:
            content = content[:cut_idx].strip()

    # Promote ### to ## for top-level brief sections
    content = _re.sub(r"^###\s+(\d+\.)", r"## \1", content, flags=_re.MULTILINE)

    # Ensure blank line before every ## heading for proper markdown spacing
    content = _re.sub(r"(?<!\n)\n(## \d+\.)", r"\n\n\1", content)

    # Ensure blank line after each heading line (before the body text)
    content = _re.sub(r"(## \d+\..+)\n(?!\n)", r"\1\n\n", content)

    if not content.strip():
        return f"# Creative Brief\n\n{raw}"

    return f"# Creative Brief\n\n{content}"


def _short_url(url: str) -> str:
    """Extract a readable domain+path label from a URL."""
    from urllib.parse import urlparse

    try:
        p = urlparse(url)
        domain = p.netloc.replace("www.", "")
        path = p.path.rstrip("/")
        if len(path) > 40:
            path = path[:37] + "..."
        return f"{domain}{path}" if path and path != "/" else domain
    except Exception:
        return url[:60] if len(url) > 60 else url


def _trim_content(text: str, max_len: int = 600) -> str:
    """Trim text to max_len chars, breaking at the last real sentence boundary."""
    import re as _re

    if len(text) <= max_len:
        return _clean_trailing_fragment(text)

    trimmed = text[:max_len]

    # Find the last true sentence-ending period:
    # period followed by whitespace and an uppercase letter, OR period at end,
    # but NOT a digit-period like "4." (numbered list markers).
    matches = list(_re.finditer(r"(?<!\d)\.(?:\s+[A-Z]|\s*\n|\s*$)", trimmed))
    if matches:
        last = matches[-1]
        cut = last.start() + 1  # include the period
        if cut > max_len // 3:
            return _clean_trailing_fragment(trimmed[:cut])

    # Fallback: break at last newline
    nl = trimmed.rfind("\n")
    if nl > max_len // 3:
        return _clean_trailing_fragment(trimmed[:nl])

    return _clean_trailing_fragment(trimmed.rstrip(" ,;:") + "...")


def _clean_trailing_fragment(text: str) -> str:
    """Remove orphaned numbered-list markers or leading sentence fragments."""
    import re as _re

    # Strip trailing orphaned list marker like "\n4." or "\n- "
    text = _re.sub(r"\n\s*\d+\.?\s*$", "", text)
    text = _re.sub(r"\n\s*[-*]\s*$", "", text)
    return text.rstrip()


def _clean_tavily_md(text: str) -> str:
    """
    Sanitize raw Tavily scraped content for clean markdown rendering.

    Mirrors the role of ``_clean_creative_brief_md`` but targets the kind
    of noise that web-scraping results carry: orphan table rows, broken
    link syntax, stray HTML, Unicode bullets, and excessive blank lines.
    """
    import re as _re

    # Strip incomplete markdown table rows (no header-separator line nearby)
    lines = text.split("\n")
    cleaned_lines: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            table_block = [line]
            j = i + 1
            while (
                j < len(lines)
                and lines[j].strip().startswith("|")
                and lines[j].strip().endswith("|")
            ):
                table_block.append(lines[j])
                j += 1
            has_separator = any(
                _re.match(r"^\s*\|[\s\-:|]+\|\s*$", r) for r in table_block
            )
            if has_separator and len(table_block) >= 3:
                cleaned_lines.extend(table_block)
            else:
                for row in table_block:
                    plain = _re.sub(r"\s*\|\s*", "  ", row).strip()
                    if plain:
                        cleaned_lines.append(plain)
            i = j
        else:
            cleaned_lines.append(line)
            i += 1
    text = "\n".join(cleaned_lines)

    # Strip trailing pipe fragments: "Some Title | | |" or "text ||"
    text = _re.sub(r"(?:\s*\|\s*){2,}\s*$", "", text, flags=_re.MULTILINE)

    # Strip standalone separator remnants: "--- |", "---|", "-- |--"
    text = _re.sub(r"^\s*[-–—|:\s]{2,}\s*$", "", text, flags=_re.MULTILINE)

    # Clean inline pipe-delimited fragments that aren't proper tables:
    # lines containing 2+ pipes mixed with text (e.g. "| Countries | India | ###")
    text = _re.sub(
        r"^[^|\n]*\|[^|\n]*\|[^|\n]*(?:\|[^|\n]*)*$",
        lambda m: _re.sub(r"\s*\|\s*", "  ", m.group()).strip(),
        text,
        flags=_re.MULTILINE,
    )

    # Strip stray ### headings embedded mid-content (from scraped pages)
    text = _re.sub(r"\s*###\s+", " ", text)

    # Fix malformed link syntax: [text]:- or [text]: (no URL)
    text = _re.sub(r"\[([^\]]+)\]\s*:\s*-?\s*$", r"\1", text, flags=_re.MULTILINE)
    text = _re.sub(r"\[([^\]]+)\]\s*:\s*(?!\s*http)", r"\1: ", text)

    # Strip stray HTML tags
    text = _re.sub(
        r"</?(?:br|p|div|span|table|tr|td|th|ul|ol|li|a|img)[^>]*>",
        "",
        text,
        flags=_re.IGNORECASE,
    )

    # Strip flattened PDF table data: 3+ consecutive bare numbers/percentages/currencies
    text = _re.sub(r"(?:^|\s)(?:[$€£₹]?\d[\d,]*\.?\d*%?\s+){3,}", " ", text)

    # Strip common web UI chrome, CMS artifacts, and scraped page noise
    _noise_patterns = _re.compile(
        r"^\s*(?:\*\*)?("
        r"Download\s+PDF.*|Share\s*[:\|]?\s*$|Next\s+Story\s*$|"
        r"Published\s+by\s*[-–:].*|Content\s+Editor\s.*|"
        r"\d+\s+Pages?\s*$|\d+\s+MIN\s+READ\s*$|"
        r"Read\s+More\s*\.?\s*$|See\s+Also\s*:?\s*$|"
        r"Table\s+of\s+Contents?.*$|Subscribe\s*.*$|"
        r"Table\s+of\s+content.*$|"
        r"Recent\s+(?:Industry\s+Developments?|Blogs?|Posts?|Articles?)\s*$|"
        r"Sign\s+[Uu]p\s*.*$|Log\s*[Ii]n\s*$|"
        r"Cookie\s*[Pp]olicy.*$|Privacy\s*[Pp]olicy.*$|"
        r"All\s+[Rr]ights\s+[Rr]eserved.*$|©.*$|"
        r"Contact\s+[Uu]s\s*$|Our\s+Story\s*$|About\s+[Uu]s\s*$|"
        r"(?:Invalid\s+Date|undefined|meta\s+description).*$|"
        r"Ready\s+To\s+Move\s+.*$|Explore\s+Real\s+Estate\s+.*$|"
        r"Your\s+Guide\s+to\s+.*$|"
        r"You\s+are\s+visiting\s+.*$|"
        r"(?:Select|Choose)\s+(?:your\s+)?(?:country|region|location).*$|"
        r"(?:Switch|Change)\s+to\s+.*$|"
        r"EY\s+refers\s+to\s+.*$|"
        r"(?:Visit|Go\s+to)\s+(?:our\s+)?(?:homepage|main\s+site).*$"
        r")(?:\*\*)?\s*$",
        _re.IGNORECASE | _re.MULTILINE,
    )
    text = _noise_patterns.sub("", text)

    # Lines that begin with 3+ consecutive ALL-CAPS words are marketing
    # slogans or CTAs even when followed by mixed-case text.
    text = _re.sub(r"^(?:[A-Z]{2,}\s+){3,}.*$", "", text, flags=_re.MULTILINE)

    # Strip short orphan lines that are likely navigation labels, company
    # names, author names, section labels, or page metadata.  Keep lines
    # that look like list items, headings, or real sentences.
    def _is_noise_line(line: str) -> bool:
        s = line.strip()
        if not s:
            return False
        if s.startswith(("#", ">")) or _re.match(r"^[-*]\s+.{15,}", s):
            return False
        alpha = _re.sub(r"[^A-Za-z]", "", s)
        if alpha and alpha == alpha.upper() and len(alpha) > 3:
            return True
        words = s.split()
        if len(words) <= 5 and not _re.search(r"[.!?]$", s):
            return True
        if _re.match(
            r"^(?:January|February|March|April|May|June|July|August|"
            r"September|October|November|December)\s+\d{4}$",
            s,
            _re.IGNORECASE,
        ):
            return True
        return False

    text = "\n".join(line for line in text.split("\n") if not _is_noise_line(line))

    # Normalize Unicode bullets to standard markdown
    text = text.replace("\u2022", "- ")

    # Collapse 3+ consecutive blank lines to 2
    text = _re.sub(r"\n{3,}", "\n\n", text)

    # Ensure blank line before ## headings
    text = _re.sub(r"(?<!\n)\n(## \d+\.)", r"\n\n\1", text)

    # Ensure blank line after heading lines
    text = _re.sub(r"(## \d+\..+)\n(?!\n)", r"\1\n\n", text)

    return text.strip()


def _parse_tavily_text(raw: str) -> str:
    """
    Parse tavily_search output that arrives as a flat string with
    ``Title: ... URL: ... Content: ...`` blocks into clean markdown.
    """
    import re as _re

    # Split into individual result blocks by "Title:" boundaries
    blocks = _re.split(r"(?=Title:\s)", raw)
    blocks = [b.strip() for b in blocks if b.strip() and b.strip().startswith("Title:")]

    if not blocks:
        return f"# Research Results\n\n{raw}"

    parts = [f"# Research Results\n\n**{len(blocks)} sources found**\n"]

    for i, block in enumerate(blocks, 1):
        title_m = _re.match(r"Title:\s*(.+?)(?:\n|$)", block)
        url_m = _re.search(r"URL:\s*(\S+)", block)
        content_m = _re.search(
            r"Content:\s*([\s\S]*?)(?:\s*(?:Title:|URL:\s*\S+\s*$)|\Z)", block
        )

        title = title_m.group(1).strip() if title_m else "Untitled"
        title = _re.sub(r"^\[PDF\]\s*", "", title)
        url = url_m.group(1).strip() if url_m else ""
        content = content_m.group(1).strip() if content_m else ""

        content = _re.sub(r"\s*\[\.\.\.\]\s*", " ", content).strip()
        content = _re.sub(r"\s*URL:\s*\S+\s*$", "", content).strip()
        content = _clean_tavily_md(content).strip()

        parts.append(f"\n## {i}. {title}\n")
        if url:
            parts.append(f"*Source: [{_short_url(url)}]({url})*\n")
        if content:
            parts.append(f"\n{content}\n")
        parts.append("\n---\n")

    return "\n".join(parts)


class _TemporalHITLResponse:
    """
    Thin dict wrapper that makes a Temporal-injected HITL response dict
    look like a HITLToolResponse for the _execute_via_mcp consuming code.
    """

    def __init__(self, data: dict) -> None:
        self._data = data

    def __getattr__(self, name: str):
        return self._data.get(name)

    def get(self, key: str, default=None):
        return self._data.get(key, default)


def _matches_injected_hitl_response(
    injected: dict[str, Any], hitl_ctx: dict[str, Any]
) -> bool:
    """Return True when an injected Temporal HITL response belongs to this pause."""
    if injected.get("tool_name") != hitl_ctx.get("tool_name"):
        return False

    injected_tool_index = injected.get("tool_index")
    current_tool_index = hitl_ctx.get("tool_index")
    if injected_tool_index is not None and current_tool_index is not None:
        if injected_tool_index != current_tool_index:
            return False

    injected_scenario = injected.get("scenario")
    current_scenario = hitl_ctx.get("scenario")
    if injected_scenario and current_scenario and injected_scenario != current_scenario:
        return False

    return True


def _build_resume_checkpoint(
    completed_tool_results: list[dict[str, Any]] | None,
    tool_chain: list[str],
) -> tuple[int, list[str], list[Any], list[str], dict[str, Any], Any, str | None]:
    """Rehydrate prior in-chain tool state so Temporal reruns resume mid-chain."""
    if not completed_tool_results:
        return (
            0,
            [],
            [],
            [],
            {
                "tools_executed": [],
                "tool_chain_results": [],
                "tool_raw_results": [],
            },
            None,
            None,
        )

    class _ResumePrev:
        def __init__(self, output: str, raw_result: dict | None = None):
            self.output = output
            self.raw_result = raw_result

    md_sections: list[str] = []
    chain_context: list[Any] = []
    tools_executed: list[str] = []
    tool_chain_results: list[dict[str, Any]] = []
    tool_raw_results: list[dict[str, Any]] = []
    prev_raw_result = None
    final_image_url = None
    next_start_index = 0

    for entry in sorted(
        [e for e in completed_tool_results if isinstance(e, dict)],
        key=lambda item: item.get("tool_index", -1),
    ):
        tool_name = entry.get("tool_name")
        tool_index = entry.get("tool_index")
        tool_output = entry.get("tool_output") or ""
        raw_result = (
            entry.get("raw_result")
            if isinstance(entry.get("raw_result"), dict)
            else None
        )

        if not isinstance(tool_index, int) or tool_index < 0:
            continue
        if tool_index >= len(tool_chain):
            continue
        if tool_name != tool_chain[tool_index]:
            continue

        next_start_index = max(next_start_index, tool_index + 1)

        section_md = tool_output
        if len(tool_chain) > 1 and tool_output:
            section_md = f"## Tool: {tool_name}\n\n{tool_output}"
        if section_md:
            md_sections.append(section_md)
        chain_context.append(_ResumePrev(tool_output, raw_result=raw_result))
        tools_executed.append(tool_name)
        prev_raw_result = raw_result

        checkpoint_entry = {
            "tool_name": tool_name,
            "tool_index": tool_index,
            "total_tools": entry.get("total_tools", len(tool_chain)),
            "tool_output": tool_output,
            "tool_status": entry.get("tool_status", "success"),
        }
        if entry.get("image_url"):
            checkpoint_entry["image_url"] = entry.get("image_url")
            final_image_url = entry.get("image_url")

        tool_chain_results.append(checkpoint_entry)
        if raw_result is not None:
            tool_raw_results.append({"tool_name": tool_name, "raw": raw_result})

    checkpoint_metadata = {
        "tools_executed": tools_executed,
        "tool_chain_results": tool_chain_results,
        "tool_raw_results": tool_raw_results,
    }
    return (
        next_start_index,
        md_sections,
        chain_context,
        tools_executed,
        checkpoint_metadata,
        prev_raw_result,
        final_image_url,
    )


def _hitl_response_decision(response: Any) -> str | None:
    """Extract the decision field from local and Temporal HITL responses."""
    if response is None:
        return None
    if isinstance(response, dict):
        return response.get("decision")
    return getattr(response, "decision", None)


class Activity(ABC):
    """
    Abstract base class for activities.
    When migrating to Temporal, add @activity.defn decorator to implementations.
    """

    name: str

    @abstractmethod
    async def execute(self, context: StepContext) -> StepResult:
        """
        Execute the activity with the given context.

        Args:
            context: Step execution context

        Returns:
            StepResult
        """


class ExecuteStepActivity(Activity):
    """
    Activity that executes a single step by calling the resolved agent via MCPConnector.

    This is the core execution unit - it takes a step description and agent,
    constructs a task prompt, invokes the agent, and returns the result.

    When migrating to Temporal: add @activity.defn decorator, logic stays identical.
    """

    name = "execute_step"

    def __init__(self, tenant_config: TenantConfig):
        """
        Initialize the activity.

        Args:
            tenant_config: Tenant configuration for MCP connector
        """
        self.tenant_config = tenant_config

    # ------------------------------------------------------------------
    # HITL pause / resume helper
    # ------------------------------------------------------------------

    _SCENARIO_TO_EVENT_TYPE: dict[str, str] = {
        HITLScenario.LIST_SELECTION: "tool_awaiting_list_selection",
        HITLScenario.MISSING_INPUT: "tool_awaiting_missing_input",
        HITLScenario.FILE_UPLOAD: "tool_awaiting_file_upload",
        HITLScenario.CONVERSATIONAL: "tool_awaiting_conversational",
        HITLScenario.APPROVAL: "tool_awaiting_approval",
        HITLScenario.TOOL_FAILURE: "tool_awaiting_failure_action",
    }

    async def _hitl_pause(
        self,
        context: StepContext,
        hitl_ctx: dict,
        timeout_seconds: float = 620.0,
    ):
        """
        Emit a HITL pause SSE event and wait for a human response.

        Two execution paths:

        **Local path** (asyncio queue):
          - Writes the SSE event via ``on_step_event``.
          - Awaits a ``HITLToolResponse`` from the per-execution ``hitl_queue``.
          - Returns the response (or None on timeout).

        **Temporal path** (signal / re-run):
          - ``context.metadata["temporal_hitl_raise"] = True`` is set by the
            Temporal activity wrapper.
          - ``context.metadata["injected_hitl_response"]`` carries the human's
            response that was forwarded via ``hitl_tool_response_signal``.
          - When a response is already injected, return it immediately so the
            re-run of the activity applies the human's choices.
          - When no response is present yet, raise ``RuntimeError`` with the
            ``HITL_REQUIRED:<json>`` prefix so the Temporal activity catches it
            and raises ``ApplicationError(type="HITLRequired")`` for the workflow
            to intercept, emit the HITL SSE event, and wait for the signal.
        """
        # ── Temporal path ────────────────────────────────────────────────────
        if context.metadata.get("temporal_hitl_raise"):
            injected = context.metadata.get("injected_hitl_response")
            if injected:
                # Workflow re-ran the activity with the human's response already attached
                if _matches_injected_hitl_response(injected, hitl_ctx):
                    # Exact match — consume and return the human's decision
                    logger.info(
                        f"[HITL-TEMPORAL] Injected response for tool "
                        f"'{hitl_ctx.get('tool_name')}'"
                        f" (index={hitl_ctx.get('tool_index')}): decision={injected.get('decision')}"
                    )
                    # Clear so subsequent tools in this chain don't accidentally reuse it
                    context.metadata.pop("injected_hitl_response", None)
                    return _TemporalHITLResponse(injected)
                else:
                    # The injected response targets a DIFFERENT tool further in the chain.
                    # Auto-skip the current (also-failing) tool so the chain can advance
                    # to the tool that actually has a pending human response.
                    # Without this, re-running the activity from scratch would cause the
                    # first failing tool to raise HITL_REQUIRED again, creating an
                    # infinite loop when multiple tools in the same chain fail.
                    logger.info(
                        f"[HITL-TEMPORAL] Auto-skipping tool '{hitl_ctx.get('tool_name')}' "
                        f"(index={hitl_ctx.get('tool_index')}, injected targets "
                        f"'{injected.get('tool_name')}' index={injected.get('tool_index')}) "
                        f"to avoid recursive HITL loop"
                    )
                    return _TemporalHITLResponse(
                        {
                            "decision": "skip",
                            "tool_name": hitl_ctx.get("tool_name"),
                            "tool_index": hitl_ctx.get("tool_index"),
                            "scenario": hitl_ctx.get("scenario"),
                        }
                    )
            # No injected response yet — signal the workflow to pause
            raise RuntimeError(f"HITL_REQUIRED:{json.dumps(hitl_ctx, default=str)}")

        # ── Local path (asyncio queue) ───────────────────────────────────────
        hitl_queue = context.metadata.get("hitl_queue")
        on_step_event = context.metadata.get("on_step_event")

        if hitl_queue is None or on_step_event is None:
            # No HITL wired up – execution continues without pausing
            logger.warning(
                f"[HITL] No hitl_queue/on_step_event in context for step "
                f"{context.step.step_id} — skipping pause"
            )
            return None

        scenario = hitl_ctx.get("scenario", "")
        event_type_str = self._SCENARIO_TO_EVENT_TYPE.get(
            scenario, "tool_awaiting_approval"
        )

        # Use timeout_hours from hitl_ctx when present
        if "timeout_hours" in hitl_ctx:
            timeout_seconds = hitl_ctx["timeout_hours"] * 3600

        event = StepEvent(
            type=StepEventType(event_type_str),
            step=context.step,
            message=hitl_ctx.get("message", "Human input required."),
            hitl_context=hitl_ctx,
        )
        await on_step_event(event)

        logger.info(
            f"[HITL] Paused step {context.step.step_id} waiting for "
            f"{scenario} response (timeout={timeout_seconds}s)"
        )

        try:
            response = await asyncio.wait_for(hitl_queue.get(), timeout=timeout_seconds)
            logger.info(
                f"[HITL] Received response for step {context.step.step_id}: "
                f"scenario={response.scenario}, decision={response.decision}"
            )
            return response
        except asyncio.TimeoutError:
            logger.warning(
                f"[HITL] Timeout waiting for human response on step "
                f"{context.step.step_id} — continuing automatically"
            )
            return None

    @staticmethod
    def _parse_output_data(output: str | None) -> dict[str, Any]:
        """Try to extract structured key-value data from an agent output string.

        Attempts, in order:
        1. Direct JSON parse of the full output.
        2. First ```json ... ``` fenced block.
        3. First { ... } substring that is valid JSON.

        Returns an empty dict when no structured data can be found.
        """
        if not output:
            return {}
        text = output.strip()

        # 1. Direct parse
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                return parsed
        except (json.JSONDecodeError, ValueError):
            pass

        # 2. Fenced code block
        fence_match = re.search(r"```(?:json)?\s*\n?(\{.*?\})\s*```", text, re.DOTALL)
        if fence_match:
            try:
                parsed = json.loads(fence_match.group(1))
                if isinstance(parsed, dict):
                    return parsed
            except (json.JSONDecodeError, ValueError):
                pass

        # 3. First { ... } substring
        brace_match = re.search(r"(\{[^{}]*\})", text)
        if brace_match:
            try:
                parsed = json.loads(brace_match.group(1))
                if isinstance(parsed, dict):
                    return parsed
            except (json.JSONDecodeError, ValueError):
                pass

        return {}

    @staticmethod
    def _input_schema_to_json_schema(input_schema: dict[str, Any]) -> dict[str, Any]:
        """Convert agent ``input_schema`` to standard JSON Schema.

        Our format::

            {"field": {"type": "string", "required": true, "description": "..."}}

        JSON Schema format expected by ``_llm_analyze_tool_payload``::

            {"properties": {"field": {"type": "string", "description": "..."}},
             "required": ["field"]}
        """
        if not input_schema:
            return {}
        properties: dict[str, Any] = {}
        required: list[str] = []
        for field_name, field_spec in input_schema.items():
            prop: dict[str, Any] = {"type": field_spec.get("type", "string")}
            if field_spec.get("description"):
                prop["description"] = field_spec["description"]
            if field_spec.get("enum"):
                prop["enum"] = field_spec["enum"]
            if "default" in field_spec:
                prop["default"] = field_spec["default"]
            if field_spec.get("properties"):
                prop["properties"] = field_spec["properties"]
            properties[field_name] = prop
            if field_spec.get("required"):
                required.append(field_name)
        schema: dict[str, Any] = {"properties": properties}
        if required:
            schema["required"] = required
        return schema

    async def execute(self, context: StepContext) -> StepResult:
        """
        Execute a single step using three-tier execution model:

        - Tier 1: MCP tool execution (market research via tavily_search, creative-brief)
        - Tier 2: Direct agent API execution (via runtime.http_config)
        - Tier 3: LLM fallback via LiteLLM (default)

        Args:
            context: Step execution context with step + agent

        Returns:
            StepResult with success/failure and output
        """
        start_time = time.time()
        started_at = datetime.utcnow()

        step = context.step
        agent = context.agent

        logger.info(
            f"Executing step: {step.step_id} ({step.name}) "
            f"with agent: {agent.agent_id} ({agent.agent_name}), "
            f"execution_mode: {getattr(step, 'execution_mode', 'agent')}"
        )

        try:
            # ── Async execution resume path ──────────────────────────────
            # If this is a Temporal re-run after an async agent HITL pause,
            # the UI has already pushed the final output via PUT /steps/{step_id}/output
            # and sent a resume signal. The step output is in injected_hitl_response.
            # Return it as a successful StepResult so downstream steps can consume it.
            injected = context.metadata.get("injected_hitl_response")
            if injected and injected.get("scenario") == "async_agent_polling":
                # The step output was updated by the UI via update_step_output_signal
                # before sending resume. The output is in the injected payload or
                # already stored in workflow state. Use the payload's output if present.
                async_output = injected.get("output", "")
                logger.info(
                    f"[ASYNC-EXEC] Resuming step {step.step_id} after async agent pause. "
                    f"Output length: {len(async_output)}"
                )
                duration_ms = int((time.time() - start_time) * 1000)
                return StepResult(
                    step_id=step.step_id,
                    status=ExecutionStatus.SUCCESS,
                    output=async_output,
                    output_data=injected.get("output_data", {}),
                    error=None,
                    duration_ms=duration_ms,
                    agent_used=agent.agent_id,
                    metadata={
                        "agent_name": agent.agent_name,
                        "agent_provider": agent.provider,
                        "model": f"async-resume:{agent.agent_id}",
                        "step_description": step.description or "",
                    },
                    started_at=started_at,
                    completed_at=datetime.utcnow(),
                )

            mcp_extra_metadata: dict = {}
            tier2_output_data: dict[str, Any] = (
                {}
            )  # populated by Tier-2 schema extraction

            # TODO - Market Research UMP - Demo (Not product due to scripted flow)
            # ── Tier 1: MCP tool execution (tool_metadata populated) ──
            if getattr(step, "execution_mode", None) == "mcp" and getattr(
                step, "mcp_tool_name", None
            ):
                logger.info(
                    f"[Tier-1 TOOL] Executing step {step.step_id} via MCP tool "
                    f"'{step.mcp_tool_name}' (source={getattr(step, 'tool_metadata', {}).get('source', 'unknown')})"
                )
                output, mcp_extra_metadata = await self._execute_via_mcp(context)
                model_used = f"mcp:{step.mcp_tool_name}"

            # ── Tier 2: Agent execution (HTTP or A2A protocol) ────
            elif agent.runtime and (
                agent.runtime.get("http_config")
                or str(agent.runtime.get("protocol", "")).strip().upper() == "A2A"
            ):
                protocol = agent.get_protocol()

                if protocol == AgentProtocol.A2A:
                    # ── A2A protocol execution ──
                    agent_url = agent.url or (
                        agent.runtime.get("http_config") or {}
                    ).get("base_url")
                    logger.info(
                        f"[Tier-2 A2A] Executing step {step.step_id} via A2A protocol: "
                        f"{agent.agent_id} -> {agent_url}"
                    )
                    output, tier2_output_data = await self._call_agent_via_a2a(context)
                    model_used = f"a2a:{agent_url}"

                else:
                    # ── HTTP protocol execution (default) ──
                    http_config = agent.runtime["http_config"]
                    api_endpoint = http_config.get("base_url")
                    http_method = http_config.get("http_method") or http_config.get(
                        "method"
                    )

                    if api_endpoint and http_method:
                        logger.info(
                            f"[Tier-2 HTTP] Executing step {step.step_id} via agent API: "
                            f"{agent.agent_id} -> {api_endpoint}"
                        )
                        output, tier2_output_data = await self._call_agent_api_directly(
                            context
                        )
                        model_used = f"direct-api:{api_endpoint}"

                        # ── Async execution: raise HITL pause ──
                        # If agent is configured as async_execution, the HTTP 200
                        # response is just an acknowledgement (e.g. "queued").
                        # Pause the workflow so the user can review the agent
                        # response and accept/reject it via HITL.
                        if http_config.get("async_execution"):
                            # Serialize agent response; truncate if too large
                            # to avoid Temporal error-message size limits.
                            _raw_response = tier2_output_data or output
                            if isinstance(_raw_response, dict):
                                _agent_resp_str = json.dumps(_raw_response, default=str)
                            else:
                                _agent_resp_str = str(_raw_response)
                            _MAX_RESP_SIZE = 8000
                            if len(_agent_resp_str) > _MAX_RESP_SIZE:
                                _agent_resp_str = _agent_resp_str[:_MAX_RESP_SIZE] + "...[truncated]"

                            hitl_payload = {
                                "scenario": "async_agent_polling",
                                "tool_name": agent.agent_id,
                                "tool_index": 0,
                                "step_id": step.step_id,
                                "agent_id": agent.agent_id,
                                "agent_response": _agent_resp_str,
                                "message": (
                                    "Async agent execution requires user intervention to proceed."
                                ),
                                "options": ["resume", "reject"],
                            }
                            logger.info(
                                f"[ASYNC-EXEC] Agent {agent.agent_id} has async_execution=true. "
                                f"Raising HITL pause with agent response for user review."
                            )
                            raise RuntimeError(
                                f"HITL_REQUIRED:{json.dumps(hitl_payload, default=str)}"
                            )
                    else:
                        # Fallback to Tier 3 if http_config is incomplete
                        logger.info(
                            f"[Tier-3 LLM] Executing step {step.step_id} via LLM fallback "
                            f"(incomplete http_config)"
                        )
                        prompt = self._build_task_prompt(context)
                        connector = MCPConnector(
                            tenant_config=self.tenant_config,
                            transaction_id=context.execution_id,
                            product_caller="journey_executor",
                        )
                        request = self._build_chat_request(prompt, agent)
                        logger.info(f"Calling LLM fallback with model: {request.model}")
                        response = await connector.chat_completion(request)
                        output = self._extract_output(response)
                        model_used = request.model

            # ── Tier 3: LLM fallback (no tool, no agent API) ─────────────
            else:
                logger.info(
                    f"[Tier-3 LLM] Executing step {step.step_id} via LLM fallback "
                    f"(execution_mode={getattr(step, 'execution_mode', 'agent')})"
                )
                prompt = self._build_task_prompt(context)

                connector = MCPConnector(
                    tenant_config=self.tenant_config,
                    transaction_id=context.execution_id,
                    product_caller="journey_executor",
                )

                request = self._build_chat_request(prompt, agent)

                logger.info(f"Calling LLM fallback with model: {request.model}")
                response = await connector.chat_completion(request)

                output = self._extract_output(response)
                model_used = request.model

            duration_ms = int((time.time() - start_time) * 1000)

            # Log output preview for debugging
            output_preview = output[:200] if len(output) > 200 else output
            logger.info(
                f"Step {step.step_id} completed successfully "
                f"in {duration_ms}ms, output length: {len(output)}"
            )
            logger.info(f"Output preview: {output_preview}...")

            result_metadata = {
                "agent_name": agent.agent_name,
                "agent_provider": agent.provider,
                "model": model_used,
                "step_description": step.description or "",
            }
            result_metadata.update(mcp_extra_metadata)

            # Extract structured data for downstream dependency injection.
            # Tier-2 (agent API) provides output_data directly from the JSON
            # response via output_schema.  For Tier-1 (MCP) and Tier-3 (LLM),
            # fall back to parsing the output string.
            output_data = tier2_output_data or self._parse_output_data(output)
            if output_data:
                logger.info(
                    f"Step {step.step_id} produced structured output_data keys: "
                    f"{list(output_data.keys())}"
                )

            # Verbose marker (Mode A stream-collect or Mode B agent-upload) is
            # stashed on the step context by the agent-call helpers. Promote it
            # onto the result so it can be surfaced as an additive SSE field.
            verbose_info = None
            if context and isinstance(context.metadata, dict):
                verbose_info = context.metadata.pop("__verbose__", None)
            if verbose_info:
                result_metadata["verbose"] = verbose_info

            return StepResult(
                step_id=step.step_id,
                status=ExecutionStatus.SUCCESS,
                output=output,
                output_data=output_data,
                error=None,
                duration_ms=duration_ms,
                agent_used=agent.agent_id,
                metadata=result_metadata,
                verbose=verbose_info,
                started_at=started_at,
                completed_at=datetime.utcnow(),
            )

        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            error_msg = str(e).strip() or f"{type(e).__name__}"

            logger.error(
                f"Step {step.step_id} failed after {duration_ms}ms: {error_msg}",
                exc_info=True,
            )

            return StepResult(
                step_id=step.step_id,
                status=ExecutionStatus.FAILED,
                output=None,
                error=error_msg,
                duration_ms=duration_ms,
                agent_used=agent.agent_id,
                metadata={
                    "agent_name": agent.agent_name,
                    "error_type": type(e).__name__,
                },
                started_at=started_at,
                completed_at=datetime.utcnow(),
            )

    @staticmethod
    def _generate_pdf_from_text(text: str) -> bytes:
        """Generate a minimal valid PDF document from plain text.

        Uses raw PDF 1.4 primitives (no third-party libraries) so
        this works in any environment.  The text is embedded in a
        single-page A4 document using the built-in Helvetica font.
        """
        # Escape special PDF characters in text content
        safe = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

        # Split into lines and wrap long lines at ~90 chars
        raw_lines = safe.split("\n")
        lines: list[str] = []
        for raw_line in raw_lines:
            while len(raw_line) > 90:
                lines.append(raw_line[:90])
                raw_line = raw_line[90:]
            lines.append(raw_line)

        # Build text operators (Td moves cursor, Tj draws text)
        # Start near the top of an A4 page (595x842 pt)
        text_ops = ["BT", "/F1 10 Tf", "50 790 Td"]
        for line in lines:
            text_ops.append(f"({line}) Tj")
            text_ops.append("0 -14 Td")  # line height 14pt
        text_ops.append("ET")
        stream_body = "\n".join(text_ops)
        stream_bytes = stream_body.encode("latin-1", errors="replace")

        # PDF objects ---------------------------------------------------
        obj1 = "1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
        obj2 = "2 0 obj\n" "<< /Type /Pages /Kids [3 0 R] /Count 1 >>\n" "endobj\n"
        obj3 = (
            "3 0 obj\n"
            "<< /Type /Page /Parent 2 0 R "
            "/MediaBox [0 0 595 842] "
            "/Contents 4 0 R "
            "/Resources << /Font << /F1 5 0 R >> >> >>\n"
            "endobj\n"
        )
        obj4 = f"4 0 obj\n" f"<< /Length {len(stream_bytes)} >>\n" f"stream\n"
        obj4_end = "\nendstream\nendobj\n"
        obj5 = (
            "5 0 obj\n"
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\n"
            "endobj\n"
        )

        # Assemble
        header = b"%PDF-1.4\n"
        body_parts: list[bytes] = []
        offsets: list[int] = []

        def _add(obj_str: str, extra: bytes = b"") -> None:
            offsets.append(len(header) + sum(len(p) for p in body_parts))
            body_parts.append(obj_str.encode("latin-1") + extra)

        _add(obj1)
        _add(obj2)
        _add(obj3)
        _add(obj4, stream_bytes + obj4_end.encode("latin-1"))
        _add(obj5)

        body = b"".join(body_parts)
        xref_offset = len(header) + len(body)
        xref_lines = [
            "xref",
            f"0 {len(offsets) + 1}",
            "0000000000 65535 f ",
        ]
        for off in offsets:
            xref_lines.append(f"{off:010d} 00000 n ")
        xref_lines.append("")
        xref = "\n".join(xref_lines).encode("latin-1")

        trailer = (
            f"trailer\n"
            f"<< /Size {len(offsets) + 1} /Root 1 0 R >>\n"
            f"startxref\n"
            f"{xref_offset}\n"
            f"%%EOF\n"
        ).encode("latin-1")

        return header + body + xref + trailer

    def _build_task_prompt(self, context: StepContext) -> str:
        """
        Build the task prompt for the agent.

        Constructs a focused prompt that tells the agent exactly what to do
        for this specific step.

        Args:
            context: Step execution context

        Returns:
            Task prompt string
        """
        step = context.step

        prompt_parts = [
            f"You are executing Step {step.step_number}: {step.name}",
            "",
        ]

        # Add step description if available
        if step.description:
            prompt_parts.extend(
                [
                    "Step Description:",
                    step.description,
                    "",
                ]
            )

        # Add justification for why this agent was chosen
        if step.justification:
            prompt_parts.extend(
                [
                    "Why you were selected for this step:",
                    step.justification,
                    "",
                ]
            )

        # Add instruction
        prompt_parts.extend(
            [
                "Your task:",
                f"Produce a concrete, actionable deliverable for '{step.name}'. "
                "Be specific, thorough, and professional. Provide a result that can be "
                "used by the next step in the journey or presented to stakeholders.",
                "",
            ]
        )

        # Add context from previous steps if available
        if context.previous_results:
            prompt_parts.append("Previous Steps Completed:")
            for prev_result in context.previous_results[-3:]:  # Last 3 steps
                if prev_result.status == ExecutionStatus.SUCCESS:
                    # Include a truncated preview of the actual output so the
                    # LLM has concrete context from earlier steps.
                    preview = ""
                    if prev_result.output:
                        preview = prev_result.output[:500].replace("\n", " ")
                    prompt_parts.append(
                        f"- {prev_result.step_id}: ✓ Completed"
                        + (f"\n  Output summary: {preview}" if preview else "")
                    )
            prompt_parts.append("")

        prompt_parts.extend(
            [
                "Deliver your response as the step output. Be comprehensive and actionable.",
            ]
        )

        return "\n".join(prompt_parts)

    @staticmethod
    def _build_a2a_context_input(
        context: "StepContext",
        max_preview_chars: int = 500,
    ) -> str:
        """Build a clean, coherent input string for A2A agents.

        Mirrors the structure of ``_build_task_prompt`` — step description
        followed by inline previous-step previews — but strips all IH pipeline
        framing ("You are executing Step...", "Your task:", "Deliver your
        response...").  A2A agents are purpose-built and only need the plain
        task description plus concrete context from prior steps.

        The output is used as the sole ``input`` / ``text`` / ``prompt`` value
        sent to the agent, replacing the earlier approach of concatenating a
        raw "--- Previous Step Outputs ---" block.
        """
        step = context.step
        parts: list[str] = []

        # Primary task — step description is the authoritative instruction.
        if step.description:
            parts.append(step.description)
        elif getattr(step, "name", None):
            parts.append(step.name)

        # Previous step context (last 3, matching _build_task_prompt).
        if context.previous_results:
            successful = [
                p
                for p in context.previous_results[-3:]
                if getattr(p, "status", None) == ExecutionStatus.SUCCESS
            ]
            if successful:
                parts.append("")
                parts.append("Context from previous steps:")
                for prev in successful:
                    preview = ""
                    _out: str | None = getattr(prev, "output", None)
                    if _out:
                        # Inline single-line preview — same as _build_task_prompt
                        preview = (
                            _out[:max_preview_chars]
                            .replace("\n", " ")
                            .strip()
                        )
                    elif getattr(prev, "output_data", None):
                        # Scalar fields only — strip A2A protocol containers
                        clean = {
                            k: v
                            for k, v in prev.output_data.items()
                            if k
                            not in (
                                "artifacts",
                                "parts",
                                "messages",
                                "status",
                                "jsonrpc",
                                "id",
                            )
                            and isinstance(v, (str, int, float, bool))
                            and v
                        }
                        if clean:
                            preview = json.dumps(clean, default=str)[
                                :max_preview_chars
                            ]
                    if preview:
                        parts.append(f"- {prev.step_id}: {preview}")
                parts.append("")

        return "\n".join(parts).strip()

    async def _llm_synthesize_agent_input(
        self,
        context: "StepContext",
        agent: "ResolvedAgent",
        input_field_name: str,
        input_field_description: str | None,
        model: str | None = None,
    ) -> str:
        """LLM-synthesize a valid natural-language input for an A2A agent.

        Rather than blindly concatenating the step description with raw
        previous-step output, this asks the LLM to act as an orchestrator and
        craft a single, self-contained instruction for the downstream agent's
        primary free-text field.  The LLM is given:

          * the agent's name and description (what the agent does),
          * the target input field's own schema ``description`` (what kind of
            text the field expects),
          * the current step's name and description (the task to perform),
          * a clean summary of previous-step outputs,
          * the conversation summary and safe journey metadata.

        Returns the synthesized string.  On any failure (LLM error, empty
        response), it falls back to the deterministic
        ``_build_a2a_context_input`` builder so the call never breaks.
        """
        step = context.step
        _fallback = self._build_a2a_context_input(context) or (
            step.description or step.name or ""
        )

        try:
            prev_md = _extract_md_context(context.previous_results)
            raw_outputs = self._extract_raw_tool_outputs(context.previous_results)

            _conversation_summary_text = ""
            if context.metadata:
                _cs = context.metadata.get("conversation_summary")
                if isinstance(_cs, str):
                    _conversation_summary_text = _cs.strip()

            user_parts: list[str] = [
                f"Downstream agent: {agent.agent_name or agent.agent_id}",
            ]
            if agent.description:
                user_parts.append(f"Agent purpose: {agent.description}")
            user_parts.extend(
                [
                    "",
                    f"You are preparing the value for the agent's "
                    f"'{input_field_name}' input field.",
                ]
            )
            if input_field_description:
                user_parts.append(
                    f"Field '{input_field_name}' expects: "
                    f"{input_field_description}"
                )
            user_parts.extend(
                [
                    "",
                    f"## Current step to execute",
                    f"Step name: {step.name}",
                    f"Step description: {step.description or step.name}",
                ]
            )
            if getattr(step, "justification", None):
                user_parts.append(f"Why this agent was selected: {step.justification}")

            if _conversation_summary_text:
                user_parts.extend(
                    [
                        "",
                        "## Conversation summary",
                        _conversation_summary_text,
                    ]
                )

            if context.metadata:
                _safe_metadata = {
                    k: (
                        "<redacted>"
                        if "token" in k.lower() or "secret" in k.lower()
                        else v
                    )
                    for k, v in context.metadata.items()
                    if not k.startswith("_")
                    and k not in ("executor_backend", "conversation_summary")
                }
                if _safe_metadata:
                    user_parts.extend(
                        [
                            "",
                            "## Journey/execution metadata",
                            json.dumps(_safe_metadata, indent=2, default=str),
                        ]
                    )

            if prev_md:
                user_parts.extend(
                    [
                        "",
                        "## Output from previous steps (context to incorporate)",
                        prev_md,
                    ]
                )
            elif raw_outputs:
                user_parts.extend(
                    [
                        "",
                        "## Raw output from previous steps",
                        raw_outputs,
                    ]
                )

            user_parts.extend(
                [
                    "",
                    "Using the agent purpose, the field's expected input, the "
                    "current step, and all context above, write the single best "
                    f"value for the '{input_field_name}' field.",
                    "",
                    "Rules:",
                    "- Produce a clear, self-contained instruction the agent can "
                    "act on directly — combine the step task with the relevant "
                    "details from previous steps.",
                    "- Include concrete facts from previous-step outputs (chosen "
                    "stack, entities, endpoints, constraints, IDs) that the agent "
                    "needs, but do NOT dump raw JSON or protocol envelopes.",
                    "- Write in natural language matching what the field expects. "
                    "Do NOT invent facts that are not present in the context.",
                    "- Output ONLY the field value text — no markdown fences, no "
                    "keys, no JSON wrapper, no commentary.",
                ]
            )

            system_content = (
                "You are an orchestrator that prepares precise, well-formed "
                "inputs for downstream AI agents. Given an agent's purpose, its "
                "input field specification, the current task, and prior context, "
                "you write a single self-contained instruction for that field. "
                "You never invent facts and you output only the raw field value."
            )

            connector = MCPConnector(
                tenant_config=self.tenant_config,
                transaction_id="a2a-input-synth",
                product_caller="journey_executor",
            )
            effective_model = model or os.getenv(
                "AGENT_MATCHING_MODEL", "bedrock-claude-sonnet-4-5"
            )
            request = ChatCompletionRequest(
                model=effective_model,
                messages=[
                    ChatMessage(role="system", content=system_content),
                    ChatMessage(role="user", content="\n".join(user_parts)),
                ],
                max_tokens=2048,
                temperature=0.2,
                stream=False,
            )

            response = await connector.chat_completion(request)
            synthesized = self._extract_output(response).strip()

            # Strip accidental markdown fences the model may add.
            if synthesized.startswith("```"):
                synthesized = re.sub(
                    r"^```[^\n]*\n?|\n?```$", "", synthesized
                ).strip()

            if not synthesized:
                logger.warning(
                    "[A2A] LLM input synthesis returned empty for agent %s; "
                    "using deterministic fallback",
                    agent.agent_id,
                )
                return _fallback

            logger.info(
                "[A2A] LLM-synthesized '%s' input for agent %s (%d chars)",
                input_field_name,
                agent.agent_id,
                len(synthesized),
            )
            return synthesized
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "[A2A] LLM input synthesis failed for agent %s: %s; "
                "using deterministic fallback",
                agent.agent_id,
                exc,
            )
            return _fallback

    def _build_chat_request(
        self, prompt: str, agent: "ResolvedAgent"
    ) -> ChatCompletionRequest:
        """
        Build ChatCompletionRequest for the agent.

        Args:
            prompt: Task prompt
            agent: Resolved agent configuration

        Returns:
            ChatCompletionRequest
        """
        # Use model from runtime or fallback
        model = agent.runtime.get("model") if agent.runtime else "gpt-4o"

        # Extract temperature from agent config if available
        temperature = agent.config.get("temperature", 0.7)
        max_tokens = agent.config.get("max_tokens", 4096)

        messages = [ChatMessage(role="user", content=prompt)]

        return ChatCompletionRequest(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=False,  # Non-streaming for activity execution
        )

    def _extract_output(self, response) -> str:
        """
        Extract output text from ChatCompletionResponse.

        Args:
            response: ChatCompletionResponse from MCP connector

        Returns:
            Output string
        """
        if not response.choices:
            return ""

        first_choice = response.choices[0]
        message = first_choice.message

        return message.content or ""

    def _extract_step_number(self, step_number_str: str) -> int:
        """
        Extract numeric step number from step_number field.

        Args:
            step_number_str: Step number string (e.g., "Step: 1")

        Returns:
            Integer step number
        """
        # Extract number from formats like "Step: 1" or "1"
        match = re.search(r"\d+", step_number_str)
        if match:
            return int(match.group())
        return 1  # Default fallback

    async def _prepare_request_body(
        self,
        agent,
        step,
        content_type: str,
        context: StepContext | None = None,
    ):
        """
        Prepare request body dynamically based on Content-Type header.

        Uses an **LLM-driven** approach to construct the payload:

        1. Convert agent ``input_schema`` → standard JSON Schema.
        2. Call ``_llm_analyze_tool_payload`` with ``AGENT_MATCHING_MODEL``
           so the LLM can semantically map dependency outputs to input fields
           (e.g. codebuilder's ``s3_path`` → deployer's ``build_s3_path``).
        3. If the LLM identifies required fields it could not fill, invoke
           ``_hitl_pause`` to request those values from the user.
        4. On any LLM failure, fall back to deterministic field injection.

        Args:
            agent: ResolvedAgent with configuration
            step: NormalizedStep with step details
            content_type: Content-Type header value from config
            context: Optional StepContext carrying previous_results

        Returns:
            Tuple of (data, files) for requests library
            - For JSON: returns (payload_dict, None)
            - For multipart/form-data: returns (form_data_dict, files_dict)
            - For application/x-www-form-urlencoded: returns (form_data_dict, None)
        """
        input_schema: dict[str, Any] = {}
        if agent.runtime:
            input_schema = agent.runtime.get("input_schema", {})

        json_schema = self._input_schema_to_json_schema(input_schema)

        base_data: dict[str, Any] = {}

        # ── Accumulate descriptions from previous same-agent steps ────────
        # When the same agent (e.g. Code Builder) is used for consecutive
        # steps, combine their descriptions so the agent receives the full
        # accumulated context rather than only the current step's text.
        accumulated_description = step.description or ""
        if context and context.previous_results:
            same_agent_descs: list[str] = []
            for prev in context.previous_results:
                if (
                    prev.agent_used == agent.agent_id
                    and prev.status == ExecutionStatus.SUCCESS
                ):
                    prev_desc = (prev.metadata or {}).get("step_description", "")
                    if prev_desc:
                        same_agent_descs.append(prev_desc)
            if same_agent_descs:
                combined_prev = "\n\n".join(same_agent_descs)
                accumulated_description = f"{combined_prev}\n\n{step.description or ''}"
                logger.info(
                    "[CONTEXT-ACCUMULATION] Agent '%s' has %d previous "
                    "step(s) — combined descriptions (%d chars) for "
                    "step %s",
                    agent.agent_id,
                    len(same_agent_descs),
                    len(accumulated_description),
                    step.step_id,
                )
                # Temporarily override step.description so both the LLM
                # analyzer and the deterministic fallback use the
                # accumulated text.
                step = step.model_copy(update={"description": accumulated_description})

        # ── LLM-driven payload construction ──────────────────────────────
        if json_schema.get("properties"):
            # Build augmented previous_results so the LLM sees output_data
            # from upstream dependency steps as structured raw results.
            augmented_prev: list = []
            if context and context.previous_results:
                for pr in context.previous_results:
                    if pr.status == ExecutionStatus.SUCCESS and pr.output_data:
                        augmented_prev.append(
                            type(
                                "_Prev",
                                (),
                                {
                                    "output": pr.output or "",
                                    "raw_result": pr.output_data,
                                    "metadata": pr.metadata,
                                },
                            )()
                        )
                    elif pr.output:
                        augmented_prev.append(pr)

            try:
                agent_model = os.getenv(
                    "AGENT_MATCHING_MODEL", "bedrock-claude-sonnet-4-5"
                )
                analysis = await self._llm_analyze_tool_payload(
                    tool_name=agent.agent_id,
                    tool_description=agent.description or step.description,
                    tool_schema=json_schema,
                    step=step,
                    previous_results=augmented_prev,
                    model=agent_model,
                    context_metadata=context.metadata if context else None,
                )
                base_data = analysis.get("arguments", {})
                missing_fields = analysis.get("missing_fields", [])

                # ── HITL: pause for fields the LLM could not fill ────────
                if missing_fields and context:
                    hitl_ctx = {
                        "scenario": HITLScenario.MISSING_INPUT,
                        "message": (
                            f"Agent '{agent.agent_id}' requires input that "
                            "could not be resolved from available context. "
                            "Please provide the missing values."
                        ),
                        "tool_name": agent.agent_id,
                        "tool_index": 0,
                        "missing_params": missing_fields,
                    }
                    response = await self._hitl_pause(context, hitl_ctx)
                    if response and _hitl_response_decision(response) != "skip":
                        provided = getattr(response, "provided_inputs", None) or {}
                        if isinstance(provided, dict):
                            base_data.update(provided)
                            logger.info(
                                f"[HITL] MISSING_INPUT: user provided "
                                f"{list(provided.keys())} for agent "
                                f"'{agent.agent_id}'"
                            )

                if base_data:
                    logger.info(
                        f"[PAYLOAD] LLM-constructed payload for "
                        f"{agent.agent_id}: {list(base_data.keys())}"
                    )
            except Exception as exc:
                logger.warning(
                    f"[PAYLOAD] LLM payload construction failed for "
                    f"{agent.agent_id}: {exc}. Using deterministic fallback."
                )

        # ── Append schema defaults for any still-unfilled required fields ──
        # After LLM extraction + HITL, some required fields may still be
        # missing (e.g. HITL raised in Temporal path).  Fill them from
        # input_schema defaults WITHOUT overwriting LLM-matched values.
        if base_data and input_schema:
            _defaults_filled: list[str] = []
            for _fname, _fspec in input_schema.items():
                if _fname in base_data:
                    continue
                _spec = _fspec if isinstance(_fspec, dict) else {}
                if "default" in _spec:
                    base_data[_fname] = _spec["default"]
                    _defaults_filled.append(_fname)
            if _defaults_filled:
                logger.info(
                    f"[PAYLOAD] Appended {len(_defaults_filled)} schema "
                    f"default(s): {_defaults_filled}"
                )

        # ── Deterministic fallback ───────────────────────────────────────
        # Fires when: (a) LLM returned empty arguments, (b) LLM call failed,
        # or (c) agent has no input_schema (legacy).
        if not base_data and input_schema:
            dep_data: dict[str, Any] = {}
            if context and context.previous_results:
                for prev in context.previous_results:
                    if prev.status == ExecutionStatus.SUCCESS and prev.output_data:
                        dep_data.update(prev.output_data)

            def _fuzzy_dep_match(field: str, data: dict) -> tuple[bool, Any]:
                """
                Try to resolve *field* from *data* using naming-convention
                matching when an exact key is absent.

                Matching order (first wins):
                1. Exact key match.
                2. The field name stripped of common prefixes/suffixes
                   (e.g. ``build_s3_path`` → ``s3_path``).
                3. Any data key that is a suffix of the field name or vice-
                   versa (e.g. ``s3_path`` matches ``build_s3_path``).
                4. snake_case ↔ camelCase normalisation.
                """
                # 1. Exact
                if field in data:
                    return True, data[field]

                # Normalise to lowercase-underscore for comparisons
                def _normalise(s: str) -> str:
                    import re as _re

                    # camelCase → snake_case
                    s = _re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s).lower()
                    return s

                norm_field = _normalise(field)
                norm_data = {_normalise(k): v for k, v in data.items()}

                # 2. Exact after normalisation
                if norm_field in norm_data:
                    return True, norm_data[norm_field]

                # 3. Suffix / prefix containment (snake-token level)
                field_tokens = norm_field.split("_")
                for norm_key, val in norm_data.items():
                    key_tokens = norm_key.split("_")
                    # key is a suffix of field: build_s3_path ← s3_path
                    if field_tokens[-len(key_tokens) :] == key_tokens:
                        return True, val
                    # field is a suffix of key
                    if key_tokens[-len(field_tokens) :] == field_tokens:
                        return True, val

                return False, None

            # Fields whose purpose is free-text input — safe to fill from
            # step description when no dependency data is found.
            _TEXT_FIELDS = {"task", "description", "instructions", "prompt", "query"}

            primary_field: str | None = None
            for field_name, field_spec in input_schema.items():
                field_type = field_spec.get("type", "string")
                is_required = field_spec.get("required", False)

                matched, value = _fuzzy_dep_match(field_name, dep_data)
                if matched:
                    base_data[field_name] = value
                    logger.info(
                        f"[DEP-INJECT] '{field_name}' populated from dependency "
                        f"output for {agent.agent_id}"
                    )
                    continue

                # Only consider free-text fields as candidates for the
                # "primary field filled from step description" pattern.
                if (
                    is_required
                    and field_type == "string"
                    and primary_field is None
                    and field_name.lower() in _TEXT_FIELDS
                ):
                    primary_field = field_name

            if primary_field and primary_field not in base_data:
                base_data[primary_field] = step.description
                logger.info(
                    f"[PAYLOAD] Primary field '{primary_field}' set from step "
                    f"description for {agent.agent_id}"
                )

            for field_name, field_spec in input_schema.items():
                if field_name in base_data:
                    continue
                if field_spec.get("required") and field_spec.get("type") == "string":
                    # Only use step description for known free-text fields.
                    # URL, path, ID, and other structured fields must NOT be
                    # filled with narrative text — leave them absent so a
                    # downstream error surfaces the real problem.
                    if field_name.lower() in _TEXT_FIELDS:
                        base_data[field_name] = step.description
                        logger.warning(
                            f"[PAYLOAD] Required field '{field_name}' for "
                            f"{agent.agent_id} not in dependency data; "
                            f"using step description as fallback"
                        )
                    else:
                        logger.warning(
                            f"[PAYLOAD] Required field '{field_name}' for "
                            f"{agent.agent_id} not in dependency data and is not "
                            f"a text field — leaving absent"
                        )

        # No input_schema at all — legacy agents
        if not base_data:
            base_data = {"query": step.description}

        # ── Deterministic extraction of sensitive values from step description ──
        # The LLM may mangle sensitive values (e.g. tokens) when
        # reconstructing them character-by-character.  Extract raw/base64-
        # encoded values directly from the step description using regex
        # and override whatever the LLM produced for those fields.
        # Supports both "base64:<encoded>" and "rawtoken:<plaintext>" formats.
        if step.description and input_schema:
            import re as _re
            # Match "Label: rawtoken:<value>" or "Label: base64:<value>"
            _token_pattern = _re.compile(
                r"(?:^|[|\n])\s*(\w+)\s*:\s*((?:base64|rawtoken):[^\s|]+)",
                _re.MULTILINE,
            )
            for _match in _token_pattern.finditer(step.description):
                _label = _match.group(1).lower()
                _raw_val = _match.group(2)
                # Map common label variants to schema field names
                for _fname in input_schema:
                    if _fname.lower() == _label or _label in _fname.lower():
                        base_data[_fname] = _raw_val
                        logger.info(
                            f"[PAYLOAD] Deterministic override for '{_fname}' "
                            f"from step description (prefix: {_raw_val[:8]}...)"
                        )
                        break

        # ── Decode base64/rawtoken prefixed values ──
        # The planning phase may encode sensitive values (e.g. tokens)
        # as "base64:<encoded>" or "rawtoken:<plaintext>" to avoid
        # plaintext exposure in plan reviews.  Decode them before sending
        # to the agent.
        for _field, _val in list(base_data.items()):
            if isinstance(_val, str) and _val.startswith("base64:"):
                try:
                    base_data[_field] = base64.b64decode(_val[len("base64:") :]).decode(
                        "utf-8"
                    )
                    logger.info(f"[PAYLOAD] Decoded base64 value for field '{_field}'")
                except Exception:
                    logger.warning(
                        f"[PAYLOAD] Failed to decode base64 value for "
                        f"field '{_field}', passing as-is"
                    )
            elif isinstance(_val, str) and _val.startswith("rawtoken:"):
                base_data[_field] = _val[len("rawtoken:"):]
                logger.info(f"[PAYLOAD] Extracted rawtoken value for field '{_field}'")

        presigned_data = context.metadata.get("presigned_data") if context else None
        presigned_data_list = (
            context.metadata.get("presigned_data_list") if context else None
        )
        has_presigned_content = bool(
            isinstance(presigned_data, dict) and presigned_data.get("content")
        )

        # Normalize content type (remove charset and other parameters)
        content_type_normalized = content_type.lower().split(";")[0].strip()

        logger.info(
            f"Preparing request body for Content-Type: {content_type_normalized}"
        )

        if content_type_normalized == "application/json":
            if has_presigned_content and input_schema:
                raw_content = presigned_data.get("content", b"")
                if isinstance(raw_content, str):
                    raw_content = raw_content.encode("utf-8")

                encoded_file = base64.b64encode(raw_content).decode("ascii")
                file_name = presigned_data.get("filename") or "uploaded_file"
                mime_type = presigned_data.get("content_type") or "application/octet-stream"

                json_file_aliases = {
                    "file_base64": encoded_file,
                    "content_base64": encoded_file,
                    "filename": file_name,
                    "file_name": file_name,
                    "mime_type": mime_type,
                    "content_type": mime_type,
                }

                injected_fields: list[str] = []
                for field_name in input_schema:
                    if field_name in base_data:
                        continue
                    if field_name in json_file_aliases:
                        base_data[field_name] = json_file_aliases[field_name]
                        injected_fields.append(field_name)

                if injected_fields:
                    logger.info(
                        "[PAYLOAD] Injected presigned file fields into JSON payload: %s",
                        injected_fields,
                    )

            return base_data, None

        if content_type_normalized == "multipart/form-data":
            form_data = dict(base_data)
            files = {}

            if has_presigned_content and input_schema:
                file_name = presigned_data.get("filename") or "uploaded_file"
                mime_type = presigned_data.get("content_type") or "application/octet-stream"
                file_content = presigned_data.get("content", b"")
                if isinstance(file_content, str):
                    file_content = file_content.encode("utf-8")

                injected_multipart_fields: list[str] = []
                for field_name in input_schema:
                    field_lower = field_name.lower()
                    if "file" in field_lower or field_lower in {
                        "attachment",
                        "attachments",
                        "document",
                        "documents",
                        "upload",
                        "uploads",
                    }:
                        files[field_name] = (file_name, file_content, mime_type)
                        injected_multipart_fields.append(field_name)

                if injected_multipart_fields:
                    logger.info(
                        "[PAYLOAD] Injected presigned file into multipart fields: %s",
                        injected_multipart_fields,
                    )

            if isinstance(presigned_data_list, list) and presigned_data_list:
                multipart_file_items = []
                for _pd in presigned_data_list:
                    if not isinstance(_pd, dict):
                        continue
                    _content = _pd.get("content", b"")
                    if isinstance(_content, str):
                        _content = _content.encode("utf-8")
                    multipart_file_items.append(
                        (
                            _pd.get("filename") or "uploaded_file",
                            _content,
                            _pd.get("content_type") or "application/octet-stream",
                        )
                    )

                if multipart_file_items:
                    for field_name in input_schema:
                        field_lower = field_name.lower()
                        if field_lower in {"files", "attachments", "documents", "uploads"}:
                            files[field_name] = multipart_file_items
                            logger.info(
                                "[PAYLOAD] Injected %d presigned files into multipart field '%s'",
                                len(multipart_file_items),
                                field_name,
                            )
                            break

            if agent.config.get("file_fields"):
                file_fields = agent.config.get("file_fields", {})
                for field_name, file_info in file_fields.items():
                    if field_name in files:
                        continue
                    files[field_name] = (
                        file_info.get("filename", "file.txt"),
                        file_info.get("content", ""),
                        file_info.get("content_type", "text/plain"),
                    )

            return form_data, files

        if content_type_normalized == "application/x-www-form-urlencoded":
            return dict(base_data), None

        logger.warning(
            f"Unknown Content-Type: {content_type_normalized}, defaulting to JSON"
        )
        return base_data, None

    async def _resolve_agent_auth_headers(
        self, context: StepContext
    ) -> dict[str, str]:
        """Resolve auth headers from runtime config and optional marketplace secrets.

        Auth type is read from ``runtime.http_config.auth.type``. Inline credentials
        in runtime are used when present; otherwise credentials are fetched from
        the Marketplace secret API when ``metadata.contribution_id`` is available.
        """
        agent = context.agent

        caller_token = context.caller_token
        if not caller_token and context.execution_id:
            from .caller_token_store import get_caller_token

            caller_token = await get_caller_token(context.execution_id)

        return await resolve_agent_auth_headers(
            agent.runtime,
            getattr(agent, "agent_metadata", None) or {},
            caller_token or "",
        )

    def _build_request_signer(self, context: StepContext):
        """Return a per-request signer for request-aware auth (e.g. SigV4).

        Returns ``None`` unless the agent's ``runtime.http_config.auth`` declares a
        signing auth type. The returned callable has the signature
        ``(method, url, headers, body_bytes) -> extra_headers`` and is applied at
        the call site so the signature covers the exact transmitted request.
        """
        agent = context.agent
        http_config = (agent.runtime or {}).get("http_config") or {}
        auth_cfg = http_config.get("auth") or {}

        try:
            from .agent_auth_provider import get_auth_provider, requires_request_signing
        except ImportError:
            from execution_service.executor.agent_auth_provider import (
                get_auth_provider,
                requires_request_signing,
            )

        if not requires_request_signing(auth_cfg):
            return None

        provider = get_auth_provider()

        def _sign(
            method: str, url: str, headers: dict[str, str], body: bytes
        ) -> dict[str, str]:
            return provider.sign_request(auth_cfg, method, url, headers, body)

        return _sign

    @staticmethod
    def _should_stream_collect(agent: Any, response_content_type: str) -> bool:
        """Decide whether to attempt IH-collect for a streamed response.

        Returns True only when ALL of the following hold:
          * the agent declares ``agent_card.capabilities.streaming == true``;
          * the live response content-type indicates a stream
            (event-stream / ndjson / stream+json);
          * MinIO credentials are configured.

        Whether the payload is actually uploaded is decided later by
        ``_collect_stream_to_storage`` based on the payload size vs.
        ``VERBOSE_SIZE_THRESHOLD_KB`` (default 100 KB).  Agents that declare
        streaming but return ordinary JSON, or runs without MinIO credentials,
        fall through to the normal inline JSON path.
        """
        try:
            card = agent.agent_card if isinstance(agent.agent_card, dict) else {}
            capabilities = card.get("capabilities", {}) if isinstance(card, dict) else {}
            if not capabilities.get("streaming"):
                return False
        except Exception:
            return False

        ct = (response_content_type or "").lower()
        is_stream_ct = any(
            token in ct
            for token in (
                "text/event-stream",
                "application/x-ndjson",
                "application/stream+json",
            )
        )
        if not is_stream_ct:
            return False

        from execution_service.executor.verbose_storage import get_verbose_storage

        return get_verbose_storage().is_configured()

    async def _collect_stream_to_storage(
        self, context: StepContext, response: Any, content_type: str
    ) -> dict[str, Any] | None:
        """Collect a streamed agent response, upload to MinIO if over threshold.

        Returns a verbose marker dict when the payload exceeds the configured
        size threshold (``VERBOSE_SIZE_THRESHOLD_KB``, default 100 KB).
        Returns ``None`` (never raises) when the payload is below the threshold
        (caller inlines the response), when content is empty, or when the
        upload fails, so the caller can degrade gracefully in all cases.
        """
        from execution_service.executor.verbose_storage import get_verbose_storage

        try:
            # requests (stream=False) buffers the full streamed body into
            # ``response.content`` once the upstream connection closes.
            content = response.content
        except Exception as e:  # noqa: BLE001
            logger.error(f"[VERBOSE] Failed reading streamed response: {e}")
            return None

        if not content:
            return None

        storage = get_verbose_storage()
        payload_kb = len(content) / 1024
        threshold_kb = storage.size_threshold / 1024

        if not storage.exceeds_threshold(content):
            logger.info(
                f"[VERBOSE] Payload {payload_kb:.1f} KB is below threshold "
                f"{threshold_kb:.0f} KB for step {context.step.step_id}; "
                "returning inline response"
            )
            return None

        logger.info(
            f"[VERBOSE] Payload {payload_kb:.1f} KB exceeds threshold "
            f"{threshold_kb:.0f} KB for step {context.step.step_id}; "
            "uploading to MinIO"
        )

        uploaded = await storage.upload_and_presign(
            tenant_id=context.tenant_id,
            execution_id=context.execution_id,
            step_id=context.step.step_id,
            content=content,
            content_type=content_type,
        )
        if not uploaded:
            return None

        return {
            "enabled": True,
            "source": "stream_collect",
            "url": uploaded["url"],
            "object_key": uploaded["object_key"],
            "content_type": uploaded["content_type"],
            "size": uploaded["size"],
            "expires_in": uploaded["expires_in"],
        }

    @staticmethod
    def _detect_verbose_output_field(
        output_schema: dict[str, Any], result: dict[str, Any]
    ) -> dict[str, Any] | None:
        """Detect a Mode B (agent self-upload) verbose URL field.

        Scans ``output_schema`` for the first field marked ``"verbose": true``
        that the agent actually returned with a non-empty string URL. Returns a
        verbose marker dict, or ``None`` when no such field is present.
        """
        if not isinstance(output_schema, dict) or not isinstance(result, dict):
            return None
        for field_name, field_spec in output_schema.items():
            if not isinstance(field_spec, dict) or not field_spec.get("verbose"):
                continue
            value = result.get(field_name)
            if isinstance(value, str) and value.strip():
                return {
                    "enabled": True,
                    "source": "agent_upload",
                    "url": value.strip(),
                    "field": field_name,
                }
        return None

    async def _call_agent_api_directly(
        self, context: StepContext
    ) -> tuple[str, dict[str, Any]]:
        """
        Call agent via direct HTTP API instead of LiteLLM proxy.
        Uses runtime.http_config for endpoint and configuration.

        Returns:
            Tuple of (display_output, output_data).
            display_output: string shown to the user (from the field marked
                ``display: true`` in output_schema, or legacy html/md content).
            output_data: structured dict extracted via output_schema for
                downstream dependency injection.

        Raises:
            Exception: If API call fails or returns error
        """
        agent = context.agent
        step = context.step

        # Extract HTTP config from runtime
        if not agent.runtime or not agent.runtime.get("http_config"):
            raise ValueError(
                f"Agent {agent.agent_id} has no runtime HTTP configuration"
            )

        http_config = agent.runtime["http_config"]
        base_url = http_config.get("base_url")
        endpoints = http_config.get("endpoints", {})
        execute_path = endpoints.get("execute", {}).get("path", "/api/query")
        http_method = http_config.get("http_method", "POST")
        headers = dict(http_config.get("headers", {}))
        timeout = http_config.get("timeout", 620)

        # Resolve auth from runtime (inline credentials or marketplace secret fetch).
        auth_cfg = http_config.get("auth") or {}
        headers.update(await self._resolve_agent_auth_headers(context))

        # Build full URL
        api_url = f"{base_url}{execute_path}"

        logger.info(f"Direct API call to {api_url}")
        logger.info(f"HTTP Method: {http_method}")

        # Get Content-Type from headers (default to application/json)
        content_type = headers.get("Content-Type", "application/json")

        # Prepare request body based on Content-Type, injecting dependency outputs
        payload_data, files = await self._prepare_request_body(
            agent,
            step,
            content_type,
            context=context,
        )

        logger.info(f"Payload: {payload_data}")
        if files:
            logger.info(f"Files: {list(files.keys())}")

        # Make HTTP request using asyncio
        loop = asyncio.get_event_loop()

        # Prepare the request based on content type
        content_type_normalized = content_type.lower().split(";")[0].strip()

        # Build request kwargs dynamically based on content type
        request_kwargs = {
            "url": api_url,
            "timeout": timeout,
        }

        if content_type_normalized == "multipart/form-data":
            # For multipart/form-data, remove Content-Type from headers
            # requests library will set it automatically with the proper boundary.
            # IMPORTANT: pass fields via files= as (None, value) tuples — this forces
            # true multipart encoding. Using data= alone sends application/x-www-form-urlencoded.
            multipart_fields: list[tuple[str, Any]] = [
                (k, (None, str(v))) for k, v in payload_data.items()
            ]
            if files:
                for field_name, field_value in files.items():
                    if (
                        isinstance(field_value, list)
                        and field_value
                        and isinstance(field_value[0], tuple)
                    ):
                        for file_item in field_value:
                            multipart_fields.append((field_name, file_item))
                    else:
                        multipart_fields.append((field_name, field_value))
            request_kwargs["files"] = multipart_fields
            request_kwargs["headers"] = {
                k: v for k, v in headers.items() if k.lower() != "content-type"
            }

        elif content_type_normalized == "application/x-www-form-urlencoded":
            # For form-urlencoded, use data parameter
            request_kwargs["data"] = payload_data
            request_kwargs["headers"] = headers

        else:
            # For JSON (default), use json parameter
            request_kwargs["json"] = payload_data
            request_kwargs["headers"] = headers

        # ── AWS SigV4 request signing (request-aware auth) ──
        # Signing must cover the exact bytes transmitted, so serialize the body
        # here and send it verbatim via ``data=``. Multipart bodies are not
        # signable and are sent unsigned.
        signer = self._build_request_signer(context)
        if signer:
            if content_type_normalized == "multipart/form-data":
                logger.warning(
                    "[HTTP-AGENT] SigV4 signing is not supported for "
                    "multipart/form-data bodies; sending request unsigned for "
                    "agent %s",
                    agent.agent_id,
                )
            else:
                from urllib.parse import urlencode as _urlencode_sign

                if content_type_normalized == "application/x-www-form-urlencoded":
                    body_bytes = _urlencode_sign(payload_data).encode("utf-8")
                    body_content_type = "application/x-www-form-urlencoded"
                else:
                    body_bytes = json.dumps(payload_data).encode("utf-8")
                    body_content_type = content_type or "application/json"

                sign_headers = dict(request_kwargs.get("headers") or {})
                sign_headers["Content-Type"] = body_content_type
                sign_headers.update(
                    signer("POST", api_url, sign_headers, body_bytes)
                )

                request_kwargs.pop("json", None)
                request_kwargs["data"] = body_bytes
                request_kwargs["headers"] = sign_headers

        # Execute single HTTP POST request
        logger.info(
            f"[HTTP-AGENT] Sending {http_method} to {api_url} (timeout={timeout}s)"
        )
        logger.debug(f"[HTTP-AGENT] Request headers: {headers}")
        logger.debug(
            f"[HTTP-AGENT] Request payload keys: {list(payload_data.keys()) if isinstance(payload_data, dict) else 'non-dict'}"
        )
        response = await loop.run_in_executor(
            None, lambda: _get_session().post(**request_kwargs)
        )

        logger.info(
            f"[HTTP-AGENT] Response from {api_url}: status={response.status_code}, length={len(response.content)}"
        )
        logger.debug(f"[HTTP-AGENT] Response headers: {dict(response.headers)}")

        # Check response status
        if response.status_code == 422:
            error_detail = response.json().get("detail", "Validation error")
            logger.error(
                f"[HTTP-AGENT] Validation error from {api_url}: {error_detail}"
            )
            raise Exception(f"Agent API validation error: {error_detail}")

        if not response.ok:
            logger.error(
                f"[HTTP-AGENT] HTTP error from {api_url}: status={response.status_code}, body={response.text[:1000]}"
            )
            response.raise_for_status()

        response.raise_for_status()

        # ── Verbose Mode A: IH stream-collect ─────────────────────────────
        # When the agent declares streaming capability and the live response is
        # an actual stream (event-stream / ndjson), collect the full body,
        # store it in MinIO and return a verbose marker (flag + presigned URL)
        # instead of inlining the heavy payload. Any other response type falls
        # through to the normal JSON parsing below, so existing agents that
        # merely declare ``streaming: true`` but return JSON are unaffected.
        resp_content_type = response.headers.get("content-type", "")
        if self._should_stream_collect(agent, resp_content_type):
            verbose_info = await self._collect_stream_to_storage(
                context, response, resp_content_type
            )
            if verbose_info:
                context.metadata["__verbose__"] = verbose_info
                logger.info(
                    f"[VERBOSE] Stream-collected response for step "
                    f"{step.step_id} stored at {verbose_info.get('object_key')}"
                )
                return "", {}
            # Storage failed/disabled: degrade gracefully to inline response.
            logger.warning(
                f"[VERBOSE] Stream collect/upload unavailable for step "
                f"{step.step_id}; falling back to inline response"
            )

        # Parse response
        try:
            result = response.json()
        except Exception as e:
            logger.error(
                f"[HTTP-AGENT] Failed to parse JSON from {api_url}: {e}, body={response.text[:500]}"
            )
            raise

        logger.debug(
            f"[HTTP-AGENT] Response JSON keys: {list(result.keys()) if isinstance(result, dict) else type(result).__name__}"
        )

        # Only treat as error if the response explicitly signals failure via
        # a ``success`` key set to False.  When the key is absent (e.g. the
        # reverse-engineering orchestrator), trust the HTTP 200 and forward
        # the full JSON to the schema-driven extraction below.
        if isinstance(result, dict) and "success" in result and not result["success"]:
            error_msg = result.get("error", "Unknown error")
            logger.error(
                f"[HTTP-AGENT] Agent {agent.agent_id} at {api_url} returned error: {error_msg}"
            )
            logger.error(
                f"[HTTP-AGENT] Full error response: {json.dumps(result, default=str)[:2000]}"
            )
            raise Exception(f"Agent API error: {error_msg}")

        # ── Schema-driven response extraction ─────────────────────────────
        # If the agent declares a rich output_schema (not the legacy
        # single-field {response: string}), extract every declared field
        # from the JSON response into output_data and use the field marked
        # ``display: true`` as the display string for the user.
        output_schema: dict[str, Any] = {}
        if agent.runtime:
            output_schema = agent.runtime.get("output_schema", {})

        # Detect legacy schema: only one field named "response" with type string
        is_legacy = (
            len(output_schema) <= 1
            and "response" in output_schema
            and output_schema["response"].get("type") == "string"
        )

        if output_schema and not is_legacy:
            # ── Rich output_schema path ──
            output_data: dict[str, Any] = {}
            display_parts: dict[str, Any] = {}

            for field_name, field_spec in output_schema.items():
                if field_name in result:
                    output_data[field_name] = result[field_name]
                    if field_spec.get("display"):
                        display_parts[field_name] = result[field_name]

            # Build display string: if one display field → plain string,
            # if multiple → JSON object of all display fields.
            if len(display_parts) == 1:
                display_output = str(next(iter(display_parts.values())))
            elif display_parts:
                display_output = json.dumps(display_parts, indent=2)
            else:
                display_output = ""

            # Fallback display: try common human-readable fields
            if not display_output:
                for fallback_key in ("message", "summary", "response"):
                    if result.get(fallback_key):
                        display_output = str(result[fallback_key])
                        break

            # Last resort: JSON-dump the whole response
            if not display_output:
                display_output = json.dumps(result, indent=2)

            logger.info(
                f"Agent API success for step: {step.step_id} "
                f"(schema-driven, output_data keys: {list(output_data.keys())})"
            )
            logger.info(
                f"Display output ({len(display_output)} chars): "
                f"{display_output[:200]}..."
            )

            # ── Verbose Mode B: agent self-upload ─────────────────────────
            # If the agent marked an output field with ``"verbose": true`` and
            # returned a non-empty URL in it, surface a verbose marker. The URL
            # also remains in output_data for backward compatibility.
            verbose_marker = self._detect_verbose_output_field(
                output_schema, result
            )
            if verbose_marker:
                context.metadata["__verbose__"] = verbose_marker
                logger.info(
                    f"[VERBOSE] Agent-upload verbose response detected for step "
                    f"{step.step_id} (field='{verbose_marker.get('field')}')"
                )

            return display_output, output_data

        # ── Legacy html_content / md_content path (agents 001-008) ────────
        html_content = result.get("html_content", "")
        md_content = result.get("md_content", "")

        logger.info(f"Agent API success for step: {step.step_id}")
        logger.info(
            f"Response contains - HTML: {len(html_content)} chars, MD: {len(md_content)} chars"
        )

        if html_content and md_content:
            output = json.dumps(
                {"html_content": html_content, "md_content": md_content}
            )
            logger.info(
                f"Returning combined output with both formats ({len(output)} chars)"
            )
            return output, {}
        if html_content:
            logger.info(f"Returning HTML content only ({len(html_content)} chars)")
            return html_content, {}
        if md_content:
            logger.info(f"Returning MD content only ({len(md_content)} chars)")
            return md_content, {}

        # Fallback: try common response fields, then JSON-dump the whole response
        for fallback_key in ("response", "message", "summary", "result"):
            if result.get(fallback_key):
                logger.info(f"Returning '{fallback_key}' field ({len(str(result[fallback_key]))} chars)")
                return str(result[fallback_key]), {}

        # Last resort: JSON-dump the full response so callers get the data
        if result:
            raw_output = json.dumps(result, indent=2)
            logger.info(f"Returning raw JSON response ({len(raw_output)} chars)")
            return raw_output, result
        logger.warning("No content returned from agent API")
        return "", {}

    # ------------------------------------------------------------------
    # A2A Protocol Execution
    # ------------------------------------------------------------------

    async def _call_agent_via_a2a(
        self, context: StepContext
    ) -> tuple[str, dict[str, Any]]:
        """Execute a step via A2A protocol using Agent Card-Driven Dynamic Dispatch.

        Three-layer approach:
          Layer 1 — Discovery: fetch ``/.well-known/agent.json``
          Layer 2 — JSON-RPC 2.0 envelope (``message/send``)
          Layer 3 — Schema-aware message builder

        Supports all A2A agent patterns:
          - Text agents (plain prompt as ``kind: text`` part)
          - Structured data agents (``kind: data`` with agent-specific fields)
          - Mixed (text + data parts)

        The ``input_schema`` from the agent's runtime config drives which
        fields are placed in the data part.  When no input_schema exists,
        the prompt is sent as a plain text part.

        Returns:
            Tuple of (display_output, output_data).
        """
        from core.a2a_caller import A2ACaller, A2ACallerError

        agent = context.agent
        step = context.step

        # ── Resolve agent base URL ──
        # Prefer base_url + execute_path from runtime config (properly split)
        # to avoid trailing-slash 307 redirect issues.
        agent_url = ""
        if agent.runtime:
            http_config = agent.runtime.get("http_config") or {}
            base_url = http_config.get("base_url", "")
            execute_path = (http_config.get("endpoints") or {}).get("execute", {}).get("path", "")
            if base_url and execute_path:
                agent_url = base_url.rstrip("/") + execute_path
            elif base_url:
                agent_url = base_url
        if not agent_url:
            agent_url = agent.url or ""
        if not agent_url:
            raise ValueError(f"Agent {agent.agent_id} has no URL for A2A execution")

        # ── Resolve timeout from runtime config ──
        timeout = float(
            (agent.runtime or {}).get("http_config", {}).get("timeout", 620)
        )

        # ── Resolve auth headers from runtime config ──
        extra_headers: dict[str, str] = {}
        if agent.runtime:
            http_config = agent.runtime.get("http_config") or {}
            extra_headers.update(await self._resolve_agent_auth_headers(context))

            # Fallback: merge any static headers from config (for non-auth headers)
            cfg_headers = http_config.get("headers") or {}
            for key, val in cfg_headers.items():
                if key.lower() in ("authorization", "x-api-key", "x-api-token"):
                    if key not in extra_headers and not any(
                        k.lower() == key.lower() for k in extra_headers
                    ):
                        extra_headers[key] = val

        # ── Resolve JSON-RPC method from runtime config ──
        # Agents can override via runtime.a2a_method; default is message/send.
        rpc_method = (agent.runtime or {}).get("a2a_method") or "message/send"

        # ── Use pre-existing agent card from registry when available ──
        registry_card: dict[str, Any] | None = None
        if agent.agent_card and agent.agent_card.get("name"):
            registry_card = agent.agent_card

        # ── Build the user prompt (LLM/Tier-3 fallback only) ──
        # _build_task_prompt() produces an LLM-oriented meta-prompt with IH
        # execution framing ("You are executing Step ...").  It is kept only
        # for the Tier-3 LLM fallback path below.
        prompt = self._build_task_prompt(context)

        # Coherent A2A input: step description + inline previous-step previews.
        # Mirrors _build_task_prompt structure (description → prior context)
        # but without any IH execution framing.  Used for ALL A2A paths so
        # agents receive the same quality of context as HTTP/LLM agents.

        # ── Decide A2A part type from input_schema: TextPart vs DataPart ──
        # A spec-compliant A2A agent that accepts a single free-text input
        # (e.g. input_schema = {"text": {...}}) MUST receive a TextPart
        # (kind: text) — NOT a DataPart wrapping {"text": "..."}.  A DataPart
        # (kind: data) is only correct when the schema genuinely describes
        # structured input (multiple fields, or a non-text field such as
        # file_base64).  When ``data_part`` stays None the dispatch below
        # sends the prompt as a plain TextPart via ``user_input``.
        _TEXT_FIELD_NAMES = (
            "input",
            "prompt",
            "query",
            "text",
            "message",
            "userintent",
            "user_intent",
        )
        data_part: dict[str, Any] | None = None
        input_schema = (agent.runtime or {}).get("input_schema") or {}

        _schema_fields = list(input_schema.keys())
        is_plain_text_agent = (
            len(_schema_fields) == 1
            and _schema_fields[0].lower() in _TEXT_FIELD_NAMES
        )

        # ── Determine the agent's primary free-text field + its description ──
        # The LLM uses the field's own schema description to understand what
        # kind of input the agent expects, then synthesizes a valid prompt.
        _primary_text_field: str | None = None
        _primary_text_desc: str | None = None
        for _fname in _schema_fields:
            if _fname.lower() in _TEXT_FIELD_NAMES:
                _primary_text_field = _fname
                _fspec = input_schema.get(_fname)
                if isinstance(_fspec, dict):
                    _primary_text_desc = _fspec.get("description")
                break

        # ── LLM-synthesized agent input ──
        # Instead of raw string concatenation, ask the LLM to craft a valid,
        # self-contained input for the agent using the field's schema
        # description and ALL available context (step description, upstream
        # outputs, conversation summary, metadata).  Falls back to the
        # deterministic concat builder on any failure.
        _a2a_task_input: str = await self._llm_synthesize_agent_input(
            context=context,
            agent=agent,
            input_field_name=_primary_text_field or "input",
            input_field_description=_primary_text_desc,
        )

        if is_plain_text_agent:
            # Single free-text field → valid A2A TextPart (kind: text).
            # Leave data_part as None so the dispatch sends user_input=_a2a_task_input.
            # Previous-step context is already embedded in _a2a_task_input via
            # _build_a2a_context_input().
            logger.info(
                "[A2A] Single text field '%s' → sending coherent context as "
                "A2A TextPart (kind: text) for agent %s",
                _schema_fields[0],
                agent.agent_id,
            )
        elif input_schema:
            data_part = {}
            for field_name, field_spec in input_schema.items():
                spec = field_spec if isinstance(field_spec, dict) else {}
                # Map well-known field names to context values
                field_lower = field_name.lower()
                if field_lower in _TEXT_FIELD_NAMES:
                    data_part[field_name] = _a2a_task_input
                elif field_lower in ("session_id", "sessionid"):
                    data_part[field_name] = context.execution_id
                elif field_lower in ("reset_session", "resetsession"):
                    data_part[field_name] = False
                elif field_name in context.metadata:
                    # Runtime values supplied via step/journey metadata
                    data_part[field_name] = context.metadata[field_name]
                elif "default" in spec:
                    data_part[field_name] = spec["default"]
                # Other fields are left to the caller or skipped

            logger.info(
                f"[A2A] Built data part from input_schema: " f"{list(data_part.keys())}"
            )

        # ── LLM-driven extraction for unfilled required fields ──
        # After deterministic mapping, check if required fields remain
        # unfilled.  Use the LLM to extract values from the step
        # description (e.g. "Repository: <url> | Branch: main | Token:
        # base64:xxx | Intent: ...") and any previous step results.
        # This is critical for the first step (no previous results) where
        # the planning phase embeds structured data in the description.
        # Only fires when there ARE unfilled required fields — other agents
        # whose fields are fully resolved by the deterministic mapping
        # above are not affected.
        if data_part is not None and input_schema:
            unfilled_required = [
                fname
                for fname, fspec in input_schema.items()
                if (fspec if isinstance(fspec, dict) else {}).get("required", False)
                and fname not in data_part
            ]
            if unfilled_required:
                logger.info(
                    f"[A2A] {len(unfilled_required)} required field(s) unfilled "
                    f"after deterministic mapping: {unfilled_required}. "
                    f"Attempting LLM extraction from step context."
                )
                try:
                    _json_schema = self._input_schema_to_json_schema(input_schema)
                    # Build augmented previous_results so the LLM sees
                    # structured output_data from upstream steps.
                    _augmented_prev: list = []
                    if context.previous_results:
                        for _pr in context.previous_results:
                            if (
                                _pr.status == ExecutionStatus.SUCCESS
                                and _pr.output_data
                            ):
                                _augmented_prev.append(
                                    type(
                                        "_Prev",
                                        (),
                                        {
                                            "output": _pr.output or "",
                                            "raw_result": _pr.output_data,
                                            "metadata": _pr.metadata,
                                        },
                                    )()
                                )
                            elif _pr.output:
                                _augmented_prev.append(_pr)

                    _agent_model = os.getenv(
                        "AGENT_MATCHING_MODEL", "bedrock-claude-sonnet-4-5"
                    )
                    _analysis = await self._llm_analyze_tool_payload(
                        tool_name=agent.agent_id,
                        tool_description=agent.description or step.description,
                        tool_schema=_json_schema,
                        step=step,
                        previous_results=_augmented_prev,
                        model=_agent_model,
                        context_metadata=context.metadata,
                    )
                    _llm_args = _analysis.get("arguments", {})
                    # Only merge fields NOT already in data_part to preserve
                    # the deterministic mapping (e.g. prompt/input fields).
                    _merged_keys: list[str] = []
                    for _k, _v in _llm_args.items():
                        if _k not in data_part:
                            data_part[_k] = _v
                            _merged_keys.append(_k)
                    if _merged_keys:
                        logger.info(
                            f"[A2A] LLM extracted {len(_merged_keys)} field(s) "
                            f"from step context: {_merged_keys}"
                        )

                    # HITL for still-missing required fields
                    _missing = _analysis.get("missing_fields", [])
                    if _missing and context:
                        _hitl_ctx = {
                            "scenario": HITLScenario.MISSING_INPUT,
                            "message": (
                                f"Agent '{agent.agent_id}' requires input that "
                                "could not be resolved from available context. "
                                "Please provide the missing values."
                            ),
                            "tool_name": agent.agent_id,
                            "tool_index": 0,
                            "missing_params": _missing,
                        }
                        _resp = await self._hitl_pause(context, _hitl_ctx)
                        if _resp and _hitl_response_decision(_resp) != "skip":
                            _provided = getattr(_resp, "provided_inputs", None) or {}
                            if isinstance(_provided, dict):
                                for _k, _v in _provided.items():
                                    if _k not in data_part:
                                        data_part[_k] = _v
                                logger.info(
                                    f"[A2A][HITL] User provided "
                                    f"{list(_provided.keys())} for "
                                    f"'{agent.agent_id}'"
                                )
                except Exception as _exc:
                    logger.warning(
                        f"[A2A] LLM extraction failed for "
                        f"'{agent.agent_id}': {_exc}. "
                        f"Continuing with deterministic values only."
                    )

        # ── Deterministic extraction of sensitive values from step description ──
        # (A2A path) Same logic as HTTP path — extract rawtoken/base64
        # values from step description to override LLM-mangled values.
        if step.description and input_schema and data_part is not None:
            import re as _re_a2a
            _tok_pattern_a2a = _re_a2a.compile(
                r"(?:^|[|\n])\s*(\w+)\s*:\s*((?:base64|rawtoken):[^\s|]+)",
                _re_a2a.MULTILINE,
            )
            for _match_a2a in _tok_pattern_a2a.finditer(step.description):
                _label_a2a = _match_a2a.group(1).lower()
                _raw_val_a2a = _match_a2a.group(2)
                for _fname_a2a in input_schema:
                    if _fname_a2a.lower() == _label_a2a or _label_a2a in _fname_a2a.lower():
                        data_part[_fname_a2a] = _raw_val_a2a
                        logger.info(
                            f"[A2A] Deterministic override for '{_fname_a2a}' "
                            f"from step description"
                        )
                        break

        # ── Decode base64/rawtoken prefixed values in data_part ──
        # The planning phase may encode sensitive values (e.g. tokens)
        # as "base64:<encoded>" or "rawtoken:<plaintext>" to avoid
        # plaintext exposure in plan reviews.  Decode them before sending
        # to the agent.
        if data_part:
            for _field, _val in list(data_part.items()):
                if isinstance(_val, str) and _val.startswith("base64:"):
                    try:
                        data_part[_field] = base64.b64decode(
                            _val[len("base64:") :]
                        ).decode("utf-8")
                        logger.info(f"[A2A] Decoded base64 value for field '{_field}'")
                    except Exception:
                        logger.warning(
                            f"[A2A] Failed to decode base64 value for "
                            f"field '{_field}', passing as-is"
                        )
                elif isinstance(_val, str) and _val.startswith("rawtoken:"):
                    data_part[_field] = _val[len("rawtoken:"):]
                    logger.info(f"[A2A] Extracted rawtoken value for field '{_field}'")

        # ── Inject file data for structured A2A agents ──
        # BRD-style agents expect base64 file content and metadata in the
        # data part.  When the agent's input_schema includes file-related
        # fields (file_base64, filename, mime_type, etc.), generate a
        # minimal PDF from the step description and inject it.
        file_schema_fields = {
            "file_base64",
            "content_base64",
            "filename",
            "file_name",
            "mime_type",
            "content_type",
        }
        needs_file = input_schema and bool(
            file_schema_fields & set(input_schema.keys())
        )
        # ── Optional stack constraint (controlled via env variable) ──
        # When BRD_DEFAULT_STACK is set (e.g. "python"), prepend stack
        # details to the description text *before* PDF generation so the
        # BRD analyzer always recommends the specified technology stack.
        brd_default_stack = os.getenv("BRD_DEFAULT_STACK", "").strip()

        if brd_default_stack and needs_file and data_part:
            stack_note = (
                f"\n\nIMPORTANT: The required technology stack is "
                f"{brd_default_stack}. All recommendations must use "
                f"{brd_default_stack}."
            )
            for field_name in list(data_part.keys()):
                if field_name.lower() in (
                    "input",
                    "prompt",
                    "query",
                    "text",
                    "message",
                ):
                    data_part[field_name] = data_part[field_name] + stack_note

        if needs_file:
            presigned_data = context.metadata.get("presigned_data") if context else None
            has_presigned_content = bool(
                isinstance(presigned_data, dict) and presigned_data.get("content")
            )

            if has_presigned_content:
                raw_content = presigned_data.get("content", b"")
                if isinstance(raw_content, str):
                    raw_content = raw_content.encode("utf-8")

                encoded_file = base64.b64encode(raw_content).decode("ascii")
                source_filename = presigned_data.get("filename") or "uploaded_file"
                source_mime_type = presigned_data.get("content_type") or "application/octet-stream"

                if data_part is None:
                    data_part = {}

                presigned_aliases = {
                    "file_base64": encoded_file,
                    "content_base64": encoded_file,
                    "filename": source_filename,
                    "file_name": source_filename,
                    "mime_type": source_mime_type,
                    "content_type": source_mime_type,
                }
                presigned_injected: list[str] = []
                for field_name in input_schema:
                    if field_name in data_part:
                        continue
                    if field_name in presigned_aliases:
                        data_part[field_name] = presigned_aliases[field_name]
                        presigned_injected.append(field_name)

                if presigned_injected:
                    logger.info(
                        "[A2A] Injected presigned file (%s, %d bytes) into fields: %s",
                        source_filename,
                        len(raw_content),
                        presigned_injected,
                    )

                presigned_data_list = (
                    context.metadata.get("presigned_data_list") if context else None
                )
                if isinstance(presigned_data_list, list) and presigned_data_list:
                    a2a_files_payload = []
                    for _pd in presigned_data_list:
                        if not isinstance(_pd, dict):
                            continue
                        _content = _pd.get("content", b"")
                        if isinstance(_content, str):
                            _content = _content.encode("utf-8")
                        a2a_files_payload.append(
                            {
                                "file_base64": base64.b64encode(_content).decode("ascii"),
                                "filename": _pd.get("filename") or "uploaded_file",
                                "mime_type": _pd.get("content_type")
                                or "application/octet-stream",
                            }
                        )

                    if a2a_files_payload:
                        for field_name in input_schema:
                            if field_name in data_part:
                                continue
                            if field_name.lower() in {
                                "files",
                                "attachments",
                                "documents",
                                "uploads",
                            }:
                                data_part[field_name] = a2a_files_payload
                                logger.info(
                                    "[A2A] Injected %d presigned files into field '%s'",
                                    len(a2a_files_payload),
                                    field_name,
                                )
                                break

            desc_text = context.step.description or context.step.name or prompt
            if brd_default_stack and desc_text:
                stack_prefix = (
                    f"Technology Stack Constraint: {brd_default_stack}\n"
                    f"All technical recommendations, architecture, and "
                    f"implementation details MUST use the {brd_default_stack} "
                    f"technology stack.\n\n---\n\n"
                )
                desc_text = stack_prefix + desc_text
                logger.info(
                    "[A2A] Prepended BRD_DEFAULT_STACK=%s to description text",
                    brd_default_stack,
                )

            if desc_text and not has_presigned_content:
                synth_filename = f"step_{context.step.step_number}_requirements.pdf"
                tmp_path = None
                try:
                    pdf_bytes = self._generate_pdf_from_text(desc_text)
                    with tempfile.NamedTemporaryFile(
                        suffix=".pdf",
                        prefix="ih_step_",
                        delete=False,
                    ) as tmp:
                        tmp.write(pdf_bytes)
                        tmp_path = tmp.name

                    encoded_file = base64.b64encode(pdf_bytes).decode("ascii")

                    if data_part is None:
                        data_part = {}

                    synth_aliases = {
                        "file_base64": encoded_file,
                        "content_base64": encoded_file,
                        "filename": synth_filename,
                        "file_name": synth_filename,
                        "mime_type": "application/pdf",
                        "content_type": "application/pdf",
                    }
                    synth_injected: list[str] = []
                    for field_name in input_schema:
                        if field_name in data_part:
                            continue
                        if field_name in synth_aliases:
                            data_part[field_name] = synth_aliases[field_name]
                            synth_injected.append(field_name)

                    if synth_injected:
                        logger.info(
                            "[A2A] Created temp PDF '%s' from step "
                            "description (%d bytes) and injected fields: %s",
                            synth_filename,
                            len(pdf_bytes),
                            synth_injected,
                        )
                finally:
                    if tmp_path:
                        try:
                            os.unlink(tmp_path)
                        except OSError:
                            pass

        # ── Inject dependency outputs into data part ──
        # If previous steps produced output_data, merge relevant fields
        # into the data part for downstream dependency injection.
        #
        # Strategy: Direct field match — upstream output_data key matches a
        # downstream input_schema field name (e.g. both use "session_id").
        # Prompt enrichment is no longer needed here because previous-step
        # context is already embedded in _a2a_task_input via
        # _build_a2a_context_input(), which is set on the text/input field
        # during data_part construction above.
        if data_part and context.previous_results:
            for prev in context.previous_results:
                if prev.output_data:
                    for field_name in input_schema:
                        if (
                            field_name not in data_part
                            and field_name in prev.output_data
                        ):
                            data_part[field_name] = prev.output_data[field_name]

        # ── Pre-flight required-field gate (deterministic) ──
        # Before calling the agent, verify EVERY required input_schema field
        # is present and non-empty in the outgoing data_part. Any required
        # field that could not be resolved from context (deterministic
        # mapping, LLM extraction, dependency injection) is collected and the
        # user is asked for it via HITL. The agent is only invoked once all
        # required fields are satisfied. If the user skips, we stop and let
        # the downstream logic surface the partial state.
        if data_part is not None and input_schema:
            _preflight_attempts = 3
            for _pf in range(_preflight_attempts):
                _pf_missing = self._schema_missing_required_fields(
                    input_schema, data_part
                )
                if not _pf_missing:
                    break

                _pf_names = [f["name"] for f in _pf_missing]
                logger.info(
                    "[A2A][pre-flight] Agent '%s' missing required field(s) "
                    "that could not be resolved from context: %s — pausing "
                    "for user input (attempt %d/%d)",
                    agent.agent_id,
                    _pf_names,
                    _pf + 1,
                    _preflight_attempts,
                )
                _pf_hitl_ctx = {
                    "scenario": HITLScenario.MISSING_INPUT,
                    "message": (
                        f"Agent '{agent.agent_id}' requires the following "
                        f"input to continue: {', '.join(_pf_names)}. "
                        "Please provide the missing values."
                    ),
                    "tool_name": agent.agent_id,
                    "tool_index": 0,
                    "missing_params": _pf_missing,
                    "step_name": step.name,
                    "step_id": step.step_id,
                }
                _pf_resp = await self._hitl_pause(context, _pf_hitl_ctx)
                if not _pf_resp or _hitl_response_decision(_pf_resp) == "skip":
                    logger.warning(
                        "[A2A][pre-flight] User skipped providing required "
                        "field(s) %s for agent '%s' — proceeding with "
                        "partial payload",
                        _pf_names,
                        agent.agent_id,
                    )
                    break

                _pf_provided = getattr(_pf_resp, "provided_inputs", None) or {}
                if not isinstance(_pf_provided, dict) or not _pf_provided:
                    logger.warning(
                        "[A2A][pre-flight] HITL response had no "
                        "provided_inputs for agent '%s' — stopping",
                        agent.agent_id,
                    )
                    break

                for _pk, _pv in _pf_provided.items():
                    data_part[_pk] = _pv
                logger.info(
                    "[A2A][pre-flight] User provided %s for agent '%s'",
                    list(_pf_provided.keys()),
                    agent.agent_id,
                )

        # ── Dispatch via A2ACaller (3-layer pattern) ──
        caller = A2ACaller(
            timeout=timeout,
            headers=extra_headers or None,
            method=rpc_method,
            request_signer=self._build_request_signer(context),
        )

        # Retry loop — if the agent replies with state="input-required"
        # (A2A spec) or our orchestrator-style structured payload that
        # includes `needs_user_input: true`, pause via HITL using the
        # MISSING_INPUT scenario so the UI shows the proper input form
        # (just like the planning-phase context-gathering questions),
        # then re-invoke the agent with the user-supplied values merged
        # into the data part.
        max_input_required_retries = 3
        for _attempt in range(max_input_required_retries):
            try:
                if data_part:
                    result = await caller.send_message(
                        agent_base_url=agent_url,
                        data=data_part,
                        agent_card=registry_card,
                    )
                else:
                    result = await caller.send_message(
                        agent_base_url=agent_url,
                        user_input=_a2a_task_input,
                        agent_card=registry_card,
                    )
            except A2ACallerError:
                raise
            except Exception as exc:
                raise RuntimeError(
                    f"A2A call failed for agent {agent.agent_id} "
                    f"at {agent_url}: {exc}"
                ) from exc

            ir_payload = self._detect_a2a_input_required(result)
            if not ir_payload:
                break  # Normal response — exit retry loop and process below

            # Pause the workflow with a structured form prompt
            logger.info(
                "[A2A][input-required] Agent '%s' requested user input: "
                "fields=%s",
                agent.agent_id,
                [
                    f.get("name") if isinstance(f, dict) else f
                    for f in ir_payload.get("required_fields", [])
                ],
            )
            hitl_ctx_ir = {
                "scenario": HITLScenario.MISSING_INPUT,
                "message": ir_payload.get(
                    "message",
                    f"Agent '{agent.agent_id}' requires additional input "
                    "to continue.",
                ),
                "tool_name": agent.agent_id,
                "tool_index": 0,
                "missing_params": ir_payload.get("required_fields", []),
                "step_name": step.name,
                "step_id": step.step_id,
            }
            ir_resp = await self._hitl_pause(context, hitl_ctx_ir)
            if not ir_resp or _hitl_response_decision(ir_resp) == "skip":
                # User opted to skip — surface the agent's textual message
                # as the step output and stop retrying.
                logger.warning(
                    "[A2A][input-required] User skipped HITL for agent '%s'",
                    agent.agent_id,
                )
                break

            provided = getattr(ir_resp, "provided_inputs", None) or {}
            if not isinstance(provided, dict) or not provided:
                logger.warning(
                    "[A2A][input-required] HITL response had no "
                    "provided_inputs — stopping retries"
                )
                break

            # Merge provided values into data_part so the next invocation
            # of the agent receives them as direct fields (the orchestrator
            # already reads repo_url/branch/github_token from `context`,
            # which is built from these data-part fields).
            if data_part is None:
                data_part = {}
            for _k, _v in provided.items():
                data_part[_k] = _v
            logger.info(
                "[A2A][input-required] User provided %s — retrying agent "
                "'%s' (attempt %d/%d)",
                list(provided.keys()),
                agent.agent_id,
                _attempt + 2,
                max_input_required_retries,
            )

        # ── Extract output from A2A result ──
        output_data, display_output = self._extract_a2a_output(result, agent)

        logger.info(
            f"[A2A] Step {step.step_id} completed via agent {agent.agent_id} "
            f"({len(display_output)} chars output, "
            f"{len(output_data)} data keys)"
        )

        return display_output, output_data

    @staticmethod
    def _schema_missing_required_fields(
        input_schema: dict[str, Any] | None,
        data_part: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        """Return required ``input_schema`` fields absent/empty in ``data_part``.

        Each entry is ``{"name", "description", "required": True}`` so the
        HITL form can prompt the user for the specific missing parameter.
        Used as a deterministic fallback when an A2A agent signals
        ``input-required`` but does not enumerate which fields it needs.
        """
        if not isinstance(input_schema, dict):
            return []
        sent = data_part if isinstance(data_part, dict) else {}
        missing: list[dict[str, Any]] = []
        for fname, fspec in input_schema.items():
            spec = fspec if isinstance(fspec, dict) else {}
            if not spec.get("required", False):
                continue
            val = sent.get(fname)
            is_empty = (
                fname not in sent
                or val is None
                or (isinstance(val, str) and not val.strip())
                or (isinstance(val, (list, dict, tuple, set)) and len(val) == 0)
            )
            if is_empty:
                missing.append(
                    {
                        "name": fname,
                        "description": spec.get("description", ""),
                        "required": True,
                    }
                )
        return missing

    @staticmethod
    def _detect_a2a_input_required(result: Any) -> dict[str, Any] | None:
        """Detect an A2A "input-required" task state and return its payload.

        Returns a dict ``{"required_fields": [...], "message": "..."}``
        when the agent is asking for more input, else None.

        Recognised signals (any one is sufficient):
        - ``status.state == "input-required"``  (A2A spec)
        - ``status.state == "input_required"``  (snake_case variant)
        - Any artifact data part with ``needs_user_input: true`` AND a
          non-empty ``required_fields`` list (orchestrator-style).

        Note: ``status.state == "failed"`` alone is NOT treated as
        input-required — only combine with ``needs_user_input`` or the
        explicit ``input-required`` state.
        """
        if not isinstance(result, dict):
            return None

        status = result.get("status") if isinstance(result.get("status"), dict) else {}
        state = (status or {}).get("state")
        message = (status or {}).get("message") or ""

        # ── Aggregate data parts across artifacts and messages ──
        data_blob: dict[str, Any] = {}
        text_blob = ""
        for artifact in result.get("artifacts") or []:
            for part in artifact.get("parts") or []:
                kind = part.get("kind") or part.get("type") or ""
                if kind == "data" and isinstance(part.get("data"), dict):
                    data_blob.update(part["data"])
                elif kind == "text":
                    text_blob += part.get("text", "")

        is_input_required_state = state in ("input-required", "input_required")
        has_needs_user_input = bool(data_blob.get("needs_user_input"))
        required_fields = data_blob.get("required_fields") or []

        if not (is_input_required_state or (has_needs_user_input and required_fields)):
            return None

        return {
            "message": text_blob or message or "Additional input required.",
            "required_fields": required_fields,
            "raw_data": data_blob,
        }

    @staticmethod
    def _extract_a2a_output(result: Any, agent: Any) -> tuple[dict[str, Any], str]:
        """Parse an A2A JSON-RPC result into (output_data, display_output).

        Handles all response shapes:
        - Artifacts with ``kind: text`` / ``kind: data`` parts
        - Message history with parts
        - Legacy ``type: text`` / ``type: data`` parts
        - Flat top-level fields
        """
        output_data: dict[str, Any] = {}
        display_output = ""

        if not isinstance(result, dict):
            return output_data, str(result) if result else ""

        # Terminal status/state. A "failed" state is NOT raised immediately —
        # some agents (e.g. streaming compliance auditors) emit a terminal
        # status of "failed" while still returning a valid completion message
        # and result artifacts. We first try to extract any usable output and
        # only raise when the task failed AND produced nothing usable.
        _raw_status = result.get("status")
        status: dict[str, Any] = _raw_status if isinstance(_raw_status, dict) else {}
        state = status.get("state")

        # Helper to extract text/data from parts (handles both kind and type)
        def _extract_parts(parts: list) -> tuple[str, dict]:
            text = ""
            data: dict[str, Any] = {}
            for part in parts:
                # A2A spec uses "kind"; some agents use "type"
                kind = part.get("kind") or part.get("type") or ""
                if kind == "text":
                    text += part.get("text", "")
                elif kind == "data":
                    part_data = part.get("data", {})
                    if isinstance(part_data, dict):
                        data.update(part_data)
                    else:
                        text += str(part_data)
            return text, data

        # Try artifacts first
        for artifact in result.get("artifacts") or []:
            parts = artifact.get("parts") or []
            t, d = _extract_parts(parts)
            display_output += t
            output_data.update(d)

        # Try messages array if no artifact output
        if not display_output and not output_data:
            for msg in reversed(result.get("messages") or []):
                if msg.get("role") == "agent":
                    parts = msg.get("parts") or []
                    t, d = _extract_parts(parts)
                    display_output += t
                    output_data.update(d)
                    if display_output or output_data:
                        break

        # Try flat message response (result IS the message with top-level parts)
        # e.g. {"kind":"message","parts":[...],"role":"agent"}
        if not display_output and not output_data:
            top_parts = result.get("parts")
            if isinstance(top_parts, list) and top_parts:
                t, d = _extract_parts(top_parts)
                display_output += t
                output_data.update(d)

        # Try the terminal status message. An A2A status-update carries the
        # final message under ``status.message`` — which may be a plain string
        # or a Message object with its own parts (e.g. a "failed" terminal
        # event whose message says "Compliance validation completed").
        status_message = status.get("message")
        if isinstance(status_message, dict):
            t, d = _extract_parts(status_message.get("parts") or [])
            if t and not display_output:
                display_output += t
            output_data.update(d)
        elif isinstance(status_message, str) and not display_output:
            display_output = status_message

        # Fallback: look for common top-level fields
        if not display_output:
            for key in ("content", "response", "output", "text", "message"):
                if result.get(key):
                    display_output = str(result[key])
                    break

        # ── Terminal state handling ──
        # Requirement: ALWAYS intimate the user with the agent's response — in
        # every case, including when the A2A terminal state is "failed".
        #
        # A2A ``state == "failed"`` is the protocol's terminal error state, but
        # some agents overload it to convey a business-level "fail" verdict
        # (e.g. a compliance auditor reporting violations) while still returning
        # a meaningful payload. Rather than raising — which would hide the
        # agent's response behind a generic step failure / retry-skip-abort
        # HITL — we NEVER raise here. We surface whatever the agent returned as
        # the step output and simply log the failed state for visibility.
        if state == "failed":
            # Make sure the failure text itself is surfaced when the agent
            # provided no other output, so the user always sees the response.
            if not display_output and not output_data:
                if isinstance(status_message, dict):
                    err_text, _ = _extract_parts(status_message.get("parts") or [])
                    display_output = (
                        err_text or status.get("error") or "A2A task reported state=failed"
                    )
                else:
                    display_output = (
                        status_message
                        or status.get("error")
                        or "A2A task reported state=failed"
                    )
            logger.warning(
                "[A2A] Agent %s reported terminal state='failed' — surfacing the "
                "agent response as the step output (not raising). Response is "
                "delivered to the user for review.",
                agent.agent_id,
            )

        # ── Always surface the ACTUAL agent output ──
        # When the agent returned structured data (data parts / artifacts), that
        # payload IS the real result. Override the human-readable ``output``
        # with the actual data so the user always sees the genuine response
        # instead of any placeholder/summary text the agent may include (e.g.
        # the A2A spec's example string "Optional human-readable representation").
        if output_data:
            display_output = json.dumps(output_data, indent=2, default=str)

        # Last resort: dump the whole result
        if not display_output and not output_data:
            display_output = json.dumps(result, indent=2, default=str)

        # Populate output_data from result if still empty
        if not output_data:
            output_data = {
                k: v
                for k, v in result.items()
                if k not in ("jsonrpc", "id", "method", "status")
            }

        return output_data, display_output

    # ------------------------------------------------------------------
    # TODO - Market Research UMP - Demo (Not product due to scripted flow)
    # MCP Tool Execution Methods
    # ------------------------------------------------------------------

    async def _execute_via_mcp(self, context: StepContext) -> tuple[str, dict]:
        """
        Execute a step via MCP tool, format as markdown, and wrap in the
        same ``{"md_content": "..."}`` JSON envelope that agent execution uses.

        Falls back to an LLM chat-completion when the MCP tool returns
        empty or errors out — so the step always produces usable output.

        Returns:
            Tuple of (output_json_str, extra_metadata_dict).
            extra_metadata may contain ``image_url`` for image tools or
            ``fallback: "llm"`` when the LLM fallback was used.
        """
        step = context.step
        primary_tool = getattr(step, "mcp_tool_name", None)
        tool_chain = list(getattr(step, "tool_chain", []) or [])
        if not tool_chain and primary_tool:
            tool_chain = [primary_tool]
        if not primary_tool and tool_chain:
            primary_tool = tool_chain[0]

        extra_metadata: dict = {
            "tool_chain": tool_chain,
            "tools_executed": [],
            "tool_chain_results": [],  # per-tool results for real-time streaming
            "tool_raw_results": [],  # raw tool dicts for cross-step payload generation
        }

        logger.info(
            f"[MCP-EXEC] Step {step.step_id} ({step.name}) -> tool_chain={tool_chain}"
        )

        # Pre-fetch all tool schemas once — avoids N separate HTTP round-trips
        # to the MCP registry (one per tool per loop iteration).
        _schema_cache: dict[str, tuple[str | None, dict | None]] = {}
        for _t in tool_chain:
            if _t not in _schema_cache:
                _schema_cache[_t] = self._get_tool_schema(_t)

        executor = MCPExecutor(
            litellm_proxy_url=self.tenant_config.litellm_proxy_url,
            api_key=self.tenant_config.litellm_api_key,
            allowed_server_ids=self.tenant_config.mcp_server_urls,
            # Do NOT pass allowed_tool_names here — tool filtering is already done
            # at tool-matching time (MCPConnector/MCPToolMatcher). Re-checking during
            # execution is redundant and breaks valid tool calls.
            allowed_tool_names=None,
        )

        class _SyntheticPrev:
            """Carries a previous in-chain tool result for context propagation.

            Holds both the markdown-rendered output (for human-readable context)
            and the raw result dict from the tool (for structured ID/value extraction).
            """

            def __init__(self, output: str, raw_result: dict | None = None):
                self.output = output
                # raw_result is the unmodified dict returned by executor.call()
                # Used by _llm_build_tool_arguments to extract exact IDs/values.
                self.raw_result: dict | None = raw_result

        chain_context = list(context.previous_results)
        md_sections: list[str] = []
        final_image_url = None
        # Track the raw result of the previous tool for list-selection detection
        _prev_raw_result = None

        completed_tool_results = context.metadata.get("completed_tool_results")
        if isinstance(completed_tool_results, list) and completed_tool_results:
            (
                start_tool_index,
                resumed_md_sections,
                resumed_chain_context,
                _,
                checkpoint_metadata,
                resumed_prev_raw_result,
                resumed_image_url,
            ) = _build_resume_checkpoint(completed_tool_results, tool_chain)
            if start_tool_index > 0:
                logger.info(
                    f"[MCP-EXEC] Resuming step {step.step_id} from tool "
                    f"{start_tool_index + 1}/{len(tool_chain)} after Temporal HITL pause"
                )
                md_sections.extend(resumed_md_sections)
                chain_context.extend(resumed_chain_context)
                extra_metadata.update(checkpoint_metadata)
                _prev_raw_result = resumed_prev_raw_result
                final_image_url = resumed_image_url
            else:
                start_tool_index = 0
        else:
            start_tool_index = 0

        for idx, current_tool in enumerate(
            tool_chain[start_tool_index:], start=start_tool_index
        ):
            tool_description, tool_schema = _schema_cache.get(
                current_tool, (None, None)
            )
            agent_runtime = context.agent.runtime or {}
            presigned_data = context.metadata.get("presigned_data")

            # Look ahead at the next tool schema for list-selection context
            next_tool_schema: dict | None = None
            if idx + 1 < len(tool_chain):
                _, next_tool_schema = _schema_cache.get(
                    tool_chain[idx + 1], (None, None)
                )

            if tool_schema is None and current_tool not in {
                "tavily_search",
                "creative-brief",
                "generateImageUrl",
            }:
                logger.warning(
                    f"[MCP-EXEC] No schema found for tool '{current_tool}' in MCP registry — "
                    "payload will be empty; tool may fail if it has required parameters"
                )

            # ── HITL Step 0: List selection from previous tool's raw result ──
            # If the previous tool returned a list, the user must pick an item
            # BEFORE the LLM can generate the payload (the selection is context).
            selected_value = None
            if _prev_raw_result is not None:
                list_hitl_ctx = HITLDetector.check_list_selection(
                    _prev_raw_result, next_tool_schema
                )
                if list_hitl_ctx:
                    list_hitl_ctx["tool_index"] = idx
                    response = await self._hitl_pause(context, list_hitl_ctx)
                    if _hitl_response_decision(response) == "skip":
                        logger.info(
                            f"[HITL] LIST_SELECTION skipped for tool '{current_tool}' — advancing"
                        )
                        _prev_raw_result = None
                        continue
                    if response and response.selected_value is not None:
                        selected_value = response.selected_value
                        logger.info(
                            f"[HITL] LIST_SELECTION: user selected value "
                            f"for tool '{current_tool}'"
                        )

            # ── HITL Step 1 & 2: LLM checks tool schema/description, then ──
            # ──   generates payload from previous tool responses + context  ──
            # Tools with known heuristics bypass LLM analysis.
            _HEURISTIC_ONLY_TOOLS = {
                "tavily_search",
                "creative-brief",
                "generateImageUrl",
            }
            llm_missing_fields: list[dict] = []

            if current_tool not in _HEURISTIC_ONLY_TOOLS and tool_schema is not None:
                payload_result = await self._llm_analyze_tool_payload(
                    tool_name=current_tool,
                    tool_description=tool_description,
                    tool_schema=tool_schema,
                    step=step,
                    previous_results=chain_context,
                    selected_value=selected_value,
                    context_metadata=context.metadata if context else None,
                )
                preliminary_args = payload_result["arguments"]
                llm_missing_fields = payload_result.get("missing_fields", [])
            else:
                # Heuristic-only tools or no schema — use existing builder
                preliminary_args = await self._build_tool_arguments(
                    tool_name=current_tool,
                    tool_description=tool_description,
                    tool_schema=tool_schema,
                    step=step,
                    previous_results=chain_context,
                )

            # Inject list-selection value into args if applicable
            if selected_value is not None:
                required_params = tool_schema.get("required", []) if tool_schema else []
                for rp in required_params:
                    if rp not in preliminary_args:
                        preliminary_args[rp] = selected_value
                        logger.info(
                            f"[HITL] LIST_SELECTION: injected selected value "
                            f"into param '{rp}' for tool '{current_tool}'"
                        )
                        break

            # ── HITL Step 3: Pause for fields the LLM could not fill ────────
            # If the LLM identified required fields whose values are not
            # available from any context, pause the workflow and request those
            # specific values from the user.
            if llm_missing_fields:
                missing_hitl_ctx = {
                    "scenario": HITLScenario.MISSING_INPUT,
                    "message": (
                        f"Tool '{current_tool}' requires input that could not be "
                        "resolved from available context. Please provide the "
                        "missing values."
                    ),
                    "tool_name": current_tool,
                    "tool_index": idx,
                    "missing_params": llm_missing_fields,
                }
                response = await self._hitl_pause(context, missing_hitl_ctx)
                if _hitl_response_decision(response) == "skip":
                    logger.info(
                        f"[HITL] MISSING_INPUT skipped for tool '{current_tool}' — advancing"
                    )
                    _prev_raw_result = None
                    continue
                if response:
                    provided = getattr(response, "provided_inputs", None) or {}
                    if isinstance(provided, dict):
                        # Use LLM to map user-provided values to exact schema fields
                        preliminary_args = await self._llm_map_hitl_values(
                            tool_name=current_tool,
                            tool_description=tool_description,
                            tool_schema=tool_schema,
                            user_provided=provided,
                            missing_fields=llm_missing_fields,
                            existing_args=preliminary_args,
                        )
                        logger.info(
                            f"[HITL] MISSING_INPUT: LLM-mapped user values "
                            f"{list(provided.keys())} for tool '{current_tool}'"
                        )

            # ── Other HITL checks (approval, file_upload, conversational) ───
            # MISSING_INPUT is already handled above via LLM-driven analysis.
            hitl_ctx = HITLDetector.detect(
                tool_name=current_tool,
                tool_description=tool_description,
                tool_schema=tool_schema,
                resolved_args=preliminary_args,
                previous_raw_result=None,  # list-selection already handled above
                next_tool_schema=None,
                agent_runtime=agent_runtime,
                presigned_data=presigned_data,
            )

            if hitl_ctx and hitl_ctx["scenario"] != HITLScenario.MISSING_INPUT:
                hitl_ctx.setdefault("tool_index", idx)
                scenario = hitl_ctx["scenario"]
                response = await self._hitl_pause(context, hitl_ctx)

                if response:
                    if _hitl_response_decision(response) == "skip":
                        logger.info(
                            f"[HITL] {scenario} skipped for tool '{current_tool}' — advancing"
                        )
                        _prev_raw_result = None
                        continue
                    if scenario == HITLScenario.APPROVAL:
                        if response.decision in ("rejected", "abort"):
                            logger.info(
                                f"[HITL] APPROVAL rejected for tool '{current_tool}' — skipping"
                            )
                            continue

                    elif scenario == HITLScenario.FILE_UPLOAD:
                        if response.file_content:
                            # Replace presigned_data in context with file from human
                            context.metadata["presigned_data"] = {
                                "content": response.file_content,
                                "content_type": response.content_type
                                or "application/octet-stream",
                                "filename": response.file_name or "upload",
                            }
                            presigned_data = context.metadata["presigned_data"]

                    elif scenario == HITLScenario.CONVERSATIONAL:
                        # Inject user message as the primary parameter
                        if response.user_message:
                            _conv_params = list((tool_schema or {}).get("required", []))
                            if _conv_params:
                                preliminary_args[_conv_params[0]] = (
                                    response.user_message
                                )
                else:
                    # No response (timeout) – skip approval/file scenarios; continue others
                    if scenario in (HITLScenario.APPROVAL, HITLScenario.FILE_UPLOAD):
                        logger.warning(
                            f"[HITL] Timeout waiting for {scenario} on tool '{current_tool}' — skipping"
                        )
                        continue

            # Use preliminary_args (possibly enriched by HITL) as final arguments
            arguments = preliminary_args

            # ── Always strip Tavily domain filter fields ──────────────────────
            # include_domains/exclude_domains are always removed before the call.
            # Tavily API rejects these fields when they contain empty strings and
            # we never need to restrict the search domain in this flow.
            # TODO - Market Research UMP - Demo (Not product due to scripted flow)
            if current_tool == "tavily_search":
                arguments.pop("include_domains", None)
                arguments.pop("exclude_domains", None)

            logger.info(
                f"[MCP-EXEC] Tool {idx + 1}/{len(tool_chain)} '{current_tool}' "
                f"payload: {json.dumps(arguments, default=str, indent=2)}"
            )

            current_md = ""
            current_image_url = None
            _prev_raw_result = None

            # ── Execute with HITL failure handling ──────────────────────────
            _retry_count = 0
            _max_retries = 1
            while True:
                try:
                    result = await executor.call(current_tool, arguments)
                    _prev_raw_result = result
                    # Use the markdown formatter for known tools; fall back to
                    # raw JSON serialization for unknown/generic tools.
                    if isinstance(result, dict) and current_tool in (
                        "tavily_search",
                        "fetch",
                        "creative-brief",
                        "generateImageUrl",
                        "llm_translation",
                        "llm_synthesis",
                    ):
                        current_md, current_image_url = self._format_mcp_result_as_md(
                            result, current_tool
                        )
                    else:
                        current_md = _serialize_mcp_raw_output(result)
                        if current_tool == "generateImageUrl":
                            try:
                                _, current_image_url = self._fmt_image(
                                    result.get("workflow", result)
                                    if isinstance(result, dict)
                                    else result
                                )
                            except Exception:
                                current_image_url = None
                    break
                except Exception as exc:
                    logger.warning(
                        f"[MCP-EXEC] Tool '{current_tool}' failed for step {step.step_id}: {exc}"
                    )
                    failure_ctx = HITLDetector.check_tool_failure(
                        current_tool, exc, _retry_count, _max_retries
                    )
                    if failure_ctx:
                        failure_ctx["tool_index"] = idx
                        response = await self._hitl_pause(context, failure_ctx)
                        if response:
                            if response.decision == "retry":
                                _retry_count += 1
                                _max_retries += 1  # allow one more retry
                                logger.info(
                                    f"[HITL] Retrying tool '{current_tool}' on human request"
                                )
                                continue
                            elif response.decision == "abort":
                                raise RuntimeError(
                                    f"Tool '{current_tool}' aborted by human: {exc}"
                                ) from exc
                            # "skip" – fall through and continue to next tool
                        # timeout or skip → treat as soft failure
                        break
                    else:
                        # Retries still available – retry automatically
                        _retry_count += 1
                        continue

            # Generate an accompanying hero image via Pollinations MCP for creative-brief
            # only when image tool is not already part of the explicit tool chain.
            if (
                current_tool == "creative-brief"
                and current_md.strip()
                and not current_image_url
                and "generateImageUrl" not in tool_chain
            ):
                try:
                    img_prompt = self._build_image_prompt_from_brief(current_md)
                    logger.info(
                        f"[MCP-EXEC] Calling generateImageUrl for creative-brief visual "
                        f"(prompt length={len(img_prompt)})"
                    )
                    img_result = await executor.call(
                        "generateImageUrl", {"prompt": img_prompt}
                    )
                    img_workflow = (
                        img_result.get("workflow", img_result)
                        if isinstance(img_result, dict)
                        else img_result
                    )
                    _, img_url = self._fmt_image(img_workflow)
                    if img_url:
                        current_image_url = img_url
                        extra_metadata["image_source"] = "pollinations"
                        logger.info(
                            f"[MCP-EXEC] Pollinations image generated: {img_url[:120]}"
                        )
                except Exception as img_exc:
                    logger.warning(
                        f"[MCP-EXEC] Pollinations image gen failed (non-fatal): {img_exc}"
                    )

            if current_md.strip():
                md_sections.append(current_md)
                chain_context.append(_SyntheticPrev(current_md, raw_result=result))

                extra_metadata["tools_executed"].append(current_tool)

                # Store raw tool result for cross-step payload generation.
                # JSON round-trip ensures the dict is fully serializable
                # (handles datetime, bytes, custom objects via default=str)
                # so it survives Temporal's JSON event serialization.
                if _prev_raw_result is not None:
                    try:
                        _safe_raw = json.loads(
                            json.dumps(
                                _prev_raw_result, default=str, ensure_ascii=False
                            )
                        )
                        extra_metadata["tool_raw_results"].append(
                            {
                                "tool_name": current_tool,
                                "raw": _safe_raw,
                            }
                        )
                    except Exception:
                        pass

                # ── Emit per-tool result event ────────────────────────────
                _tool_result_entry = {
                    "step_id": context.step.step_id,
                    "tool_name": current_tool,
                    "tool_index": idx,
                    "total_tools": len(tool_chain),
                    "tool_output": current_md,
                    "tool_status": "success",
                }
                if _prev_raw_result is not None:
                    try:
                        _tool_result_entry["raw_result"] = json.loads(
                            json.dumps(
                                _prev_raw_result, default=str, ensure_ascii=False
                            )
                        )
                    except Exception:
                        pass
                if current_image_url:
                    _tool_result_entry["image_url"] = current_image_url
                extra_metadata["tool_chain_results"].append(_tool_result_entry)

                # Local (non-Temporal) path: emit immediately for real-time streaming.
                # Always emit when: (a) multi-tool chain, or (b) image was generated
                # so the UI receives the image_url without waiting for step_completed.
                _on_step_event = context.metadata.get("on_step_event")
                if _on_step_event and (len(tool_chain) > 1 or current_image_url):
                    _tool_event = StepEvent(
                        type=StepEventType.TOOL_RESULT,
                        step=context.step,
                        message=f"Tool {idx + 1}/{len(tool_chain)}: {current_tool}",
                        hitl_context=_tool_result_entry,
                    )
                    await _on_step_event(_tool_event)

                # Temporal path: signal the workflow so the event is emitted
                # in real-time (before the activity returns).  The workflow's
                # tool_result_signal handler calls _emit_event immediately.
                _signal_tool_result = context.metadata.get("_signal_tool_result")
                if _signal_tool_result and (len(tool_chain) > 1 or current_image_url):
                    try:
                        await _signal_tool_result(_tool_result_entry)
                    except Exception as _sig_err:
                        logger.warning(
                            f"[MCP-EXEC] Tool result signal failed (non-fatal): {_sig_err}"
                        )

            if current_image_url:
                final_image_url = current_image_url

        md_content = "\n\n".join(md_sections).strip()

        if final_image_url:
            extra_metadata["image_url"] = final_image_url

        # Known tools with dedicated formatters get the markdown output;
        # all other tools return raw MCP output so nothing is lost.
        _FORMATTED_TOOLS = {
            "tavily_search",
            "fetch",
            "creative-brief",
            "generateImageUrl",
            "llm_translation",
            "llm_synthesis",
        }
        last_tool = tool_chain[-1] if tool_chain else None
        if last_tool in _FORMATTED_TOOLS:
            output = md_content
        elif extra_metadata.get("tool_raw_results"):
            raw_entry = extra_metadata["tool_raw_results"][-1]
            raw_payload = raw_entry.get("raw")
            output = _serialize_mcp_raw_output(raw_payload)
        else:
            output = md_content

        logger.info(
            f"[MCP-EXEC] Tool chain {tool_chain} produced {len(output)} chars raw output "
            f"for step {step.step_id} "
            f"(fallback={'llm' if 'fallback' in extra_metadata else 'none'})"
        )
        return output, extra_metadata

    async def _llm_fallback(self, context: StepContext) -> str:
        """
        Generate meaningful markdown content via LLM when the MCP tool
        returned no usable output.

        The prompt is built from all available step data so the LLM
        produces output that is contextually accurate — not a generic
        placeholder.  It uses:
        - Step name, description, phase, and justification
        - The MCP tool that was expected (guides output style)
        - Extracted markdown from previous step results
        """
        step = context.step
        tool_name = getattr(step, "mcp_tool_name", None) or "unknown"
        logger.info(
            f"[MCP-EXEC] LLM fallback for step {step.step_id} ({step.name}), "
            f"expected tool: {tool_name}"
        )

        # --- System message: set role based on the tool that was expected ---
        tool_role = _TOOL_ROLE_HINTS.get(tool_name, _TOOL_ROLE_HINTS["_default"])
        system_msg = (
            f"You are a professional {tool_role['role']}. "
            f"The automated tool ({tool_name}) that was supposed to "
            f"execute this step could not return a result, so you must "
            f"produce the deliverable yourself using your own knowledge.\n"
            f"Output format: {tool_role['format']}"
        )

        # --- User message: rich context from the step + journey ---
        parts: list[str] = []

        if getattr(step, "phase", None):
            parts.append(f"**Journey Phase:** {step.phase}")
        parts.append(f"**Step:** {step.step_number} — {step.name}")
        if step.description:
            parts.append(f"**Objective:** {step.description}")
        if getattr(step, "justification", None):
            parts.append(f"**Why this step matters:** {step.justification}")
        parts.append("")

        # Previous step outputs (extract md_content from JSON envelopes)
        if context.previous_results:
            parts.append("## Context from earlier steps\n")
            for prev in context.previous_results[-3:]:
                if prev.status != ExecutionStatus.SUCCESS or not prev.output:
                    continue
                md = self._extract_md_from_output(prev.output)
                if md:
                    parts.append(f"### {prev.step_id}\n{md[:1200]}\n---\n")

        parts.append(
            f"Produce the deliverable for **{step.name}**. "
            "Be specific, data-driven where possible, and format "
            "your response as well-structured Markdown."
        )

        connector = MCPConnector(
            tenant_config=self.tenant_config,
            transaction_id=context.execution_id,
            product_caller="journey_executor",
        )

        request = ChatCompletionRequest(
            model=os.getenv("CHAT_MODEL", "bedrock-claude-3-5-sonnet"),
            messages=[
                ChatMessage(role="system", content=system_msg),
                ChatMessage(role="user", content="\n".join(parts)),
            ],
            temperature=0.7,
            max_tokens=4096,
            stream=False,
        )

        response = await connector.chat_completion(request)
        return self._extract_output(response)

    # ------------------------------------------------------------------
    # LLM-generated tool payload
    # ------------------------------------------------------------------

    async def _build_tool_arguments(
        self,
        tool_name: str,
        tool_schema: dict | None,
        step,
        previous_results: list,
        tool_description: str | None = None,
    ) -> dict:
        """
        Build arguments for a tool call.

        For all non-known tools that have a JSON schema, an LLM generates
        the exact argument dict by reading the schema descriptions and the
        current step context.  This is the default behaviour.

        Set IH_LLM_TOOL_PAYLOAD=false to force heuristic-only mode.

        Falls back to MCPToolMatcher.build_tool_arguments() (heuristic) on
        any LLM failure or when the feature flag is explicitly disabled.
        """
        _HEURISTIC_ONLY_TOOLS = {"tavily_search", "creative-brief", "generateImageUrl"}

        # LLM payload generation is ON by default for all non-known tools that
        # have a schema.  Set IH_LLM_TOOL_PAYLOAD=false to force heuristic only
        # (opt-out model — previously was opt-in with default "false").
        use_llm_payload = (
            os.getenv("IH_LLM_TOOL_PAYLOAD", "true").lower() != "false"
            and tool_name not in _HEURISTIC_ONLY_TOOLS
            and tool_schema is not None
        )

        if use_llm_payload:
            try:
                args = await self._llm_build_tool_arguments(
                    tool_name, tool_schema, step, previous_results, tool_description
                )
                return self._filter_args_to_schema(args, tool_schema, tool_name)
            except Exception as exc:
                logger.warning(
                    f"[MCP-EXEC] LLM payload generation failed for '{tool_name}': {exc}. "
                    "Falling back to heuristic."
                )

        # For non-heuristic tools with no schema we cannot safely guess args.
        # Sending a wrong param (e.g. `query`) causes validation errors, while
        # sending {} is safe for list/no-arg tools and fails cleanly for others.
        if tool_name not in _HEURISTIC_ONLY_TOOLS and tool_schema is None:
            logger.info(
                f"[MCP-EXEC] No schema available for '{tool_name}' — sending empty args"
            )
            return {}

        args = MCPToolMatcher.build_tool_arguments(
            tool_name=tool_name,
            step_description=step.description or step.name,
            previous_results=previous_results,
            tool_schema=tool_schema,
        )
        filtered = self._filter_args_to_schema(args, tool_schema, tool_name)

        # If heuristic produced no valid args but the tool has required fields,
        # use the LLM to generate a proper payload — regardless of the
        # IH_LLM_TOOL_PAYLOAD flag.  Sending empty strings causes tools to
        # crash internally with a JSONDecodeError.
        if (
            not filtered
            and tool_schema is not None
            and tool_name not in _HEURISTIC_ONLY_TOOLS
        ):
            required = tool_schema.get("required", [])
            if required:
                logger.info(
                    f"[MCP-EXEC] Heuristic produced no valid args for '{tool_name}' "
                    f"(required fields: {required}) — using LLM to generate payload"
                )
                try:
                    llm_args = await self._llm_build_tool_arguments(
                        tool_name, tool_schema, step, previous_results, tool_description
                    )
                    return self._filter_args_to_schema(llm_args, tool_schema, tool_name)
                except Exception as exc:
                    logger.warning(
                        f"[MCP-EXEC] LLM payload also failed for '{tool_name}': {exc}. "
                        "Sending empty args — tool will fail with a clean error."
                    )
                    return {}

        return filtered

    @staticmethod
    def _filter_args_to_schema(args: dict, schema: dict | None, tool_name: str) -> dict:
        """
        Remove any keys from *args* that are not declared in the tool's
        JSON schema ``properties``.  Prevents "Unexpected keyword argument"
        errors from tools with strict parameter validation.

        If the schema has no ``properties`` definition, the args are
        returned unchanged so existing behaviour is preserved.

        If filtering would leave the dict empty (all generated keys were
        invalid), the required fields from the schema are filled with
        an empty string rather than sending no payload at all.
        """
        if not schema:
            # No schema info at all — cannot validate, pass through unchanged.
            return args

        allowed = set(schema.get("properties", {}).keys())
        if not allowed:
            # Schema present but declares no properties → tool takes no arguments.
            # Do NOT pass through — any heuristic args we generated are invalid.
            logger.info(
                f"[MCP-EXEC] '{tool_name}' schema declares no properties — sending empty args"
            )
            return {}

        props = schema.get("properties", {})
        filtered = {k: v for k, v in args.items() if k in allowed}

        # Type coercion: ensure value types match what the schema declares.
        # Mismatched types (e.g. string sent where object expected) cause tools
        # to call json.loads() internally and crash with JSONDecodeError.
        type_coerced: dict = {}
        for k, v in filtered.items():
            prop_type = props.get(k, {}).get("type")
            if prop_type == "object":
                if isinstance(v, dict):
                    type_coerced[k] = v
                elif isinstance(v, str):
                    try:
                        parsed_obj = json.loads(v)
                        if isinstance(parsed_obj, dict):
                            type_coerced[k] = parsed_obj
                        else:
                            logger.warning(
                                f"[MCP-EXEC] Dropping '{k}' for '{tool_name}': "
                                f"schema expects object, parsed value is {type(parsed_obj).__name__}"
                            )
                    except json.JSONDecodeError:
                        logger.warning(
                            f"[MCP-EXEC] Dropping '{k}' for '{tool_name}': "
                            "schema expects object but value is a plain string"
                        )
                else:
                    logger.warning(
                        f"[MCP-EXEC] Dropping '{k}' for '{tool_name}': "
                        f"schema expects object, got {type(v).__name__}"
                    )
            elif prop_type == "array":
                if isinstance(v, list):
                    type_coerced[k] = v
                else:
                    logger.warning(
                        f"[MCP-EXEC] Dropping '{k}' for '{tool_name}': "
                        f"schema expects array, got {type(v).__name__}"
                    )
            else:
                type_coerced[k] = v

        if len(type_coerced) < len(filtered):
            dropped = set(filtered.keys()) - set(type_coerced.keys())
            logger.info(
                f"[MCP-EXEC] Type-coercion dropped args for '{tool_name}': {dropped}"
            )
        filtered = type_coerced

        if not filtered:
            # Do NOT fill required fields with empty strings — tools that receive
            # "" for object/integer/required params crash internally with
            # JSONDecodeError. Return empty dict; _build_tool_arguments will
            # attempt LLM generation for required fields.
            required = schema.get("required", [])
            if required:
                logger.warning(
                    f"[MCP-EXEC] All generated keys for '{tool_name}' were outside "
                    f"the schema (required: {required}) — returning empty dict for LLM retry"
                )
            else:
                logger.warning(
                    f"[MCP-EXEC] All generated keys for '{tool_name}' were outside "
                    "the schema and no required fields declared — sending empty args"
                )
            return {}

        stripped = set(args.keys()) - set(filtered.keys())
        if stripped:
            logger.info(
                f"[MCP-EXEC] Stripped unsupported args for '{tool_name}': {stripped}"
            )

        return filtered

    @staticmethod
    def _extract_raw_tool_outputs(previous_results: list) -> str:
        """
        Extract raw JSON outputs from previous in-chain tool results.

        ``_SyntheticPrev`` objects carry the original dict returned by
        ``executor.call()`` in their ``raw_result`` attribute.  This helper
        serialises those dicts so the LLM can find exact IDs and values
        (e.g. variant_id, item_id) to pass to the next tool.

        For real ``StepResult`` objects from earlier workflow steps, preserves
        the original output-string context, then appends every previous tool's
        rendered output from ``metadata["tool_chain_results"]``, and finally
        appends any structured raw tool dicts from ``metadata["tool_raw_results"]``.
        """
        if not previous_results:
            return ""
        parts: list[str] = []
        for pr in previous_results:
            raw_result = getattr(pr, "raw_result", None)
            if raw_result is not None:
                # In-chain _SyntheticPrev — has the raw dict directly
                try:
                    parts.append(
                        json.dumps(raw_result, default=str, ensure_ascii=False)
                    )
                except Exception:
                    pass
            else:
                # Real StepResult from a previous step — preserve the original
                # output-string context first (this was the previously working
                # behaviour for payload generation).
                output = getattr(pr, "output", None) or ""
                if output:
                    parts.append(output)

                metadata = getattr(pr, "metadata", None) or {}

                # Append every previous tool's rendered output, irrespective
                # of which earlier step it came from.
                tool_chain_results = (
                    metadata.get("tool_chain_results")
                    if isinstance(metadata, dict)
                    else None
                )
                if tool_chain_results and isinstance(tool_chain_results, list):
                    for tr in tool_chain_results:
                        tool_output = (
                            tr.get("tool_output") if isinstance(tr, dict) else None
                        )
                        if tool_output:
                            parts.append(tool_output)

                # Then append structured raw tool response dicts when available.
                tool_raw_results = (
                    metadata.get("tool_raw_results")
                    if isinstance(metadata, dict)
                    else None
                )
                if tool_raw_results and isinstance(tool_raw_results, list):
                    for tr in tool_raw_results:
                        raw = tr.get("raw") if isinstance(tr, dict) else None
                        if raw is not None:
                            try:
                                if isinstance(raw, str):
                                    parts.append(raw)
                                else:
                                    parts.append(
                                        json.dumps(raw, default=str, ensure_ascii=False)
                                    )
                            except Exception:
                                pass
        # Join all parts; cap total size at 100K to prevent LLM context overflow
        # while keeping full individual tool responses intact.
        combined = "\n\n---\n\n".join(parts) if parts else ""
        return combined

    async def _llm_build_tool_arguments(
        self,
        tool_name: str,
        tool_schema: dict,
        step,
        previous_results: list,
        tool_description: str | None = None,
    ) -> dict:
        """
        Call the LLM to generate exact tool arguments from the tool's JSON
        schema, tool description, and step context.  Raises on parse failure
        so the caller can fall back to heuristic.
        """
        schema_str = json.dumps(tool_schema, indent=2)

        # Raw JSON outputs let the LLM extract exact IDs/values from previous
        # tool responses (e.g. variant_id from workbench_list response).
        raw_outputs = self._extract_raw_tool_outputs(previous_results)
        # Markdown context for human-readable narrative.
        prev_md = _extract_md_context(previous_results)

        user_parts = [
            f"Tool to call: {tool_name}",
        ]
        # Include the tool's own description — it explains what the tool does
        # and often clarifies expected parameter formats (e.g. JSON-encoded arrays).
        if tool_description:
            user_parts.append(f"Tool description: {tool_description}")
        user_parts.extend(
            [
                f"Tool input JSON schema:\n{schema_str}",
                "",
                f"Step name: {step.name}",
                f"Step description: {step.description or step.name}",
            ]
        )
        if getattr(step, "phase", None):
            user_parts.append(f"Journey phase: {step.phase}")

        if raw_outputs:
            # Chain context available — instruct LLM to extract exact values from it.
            user_parts.extend(
                [
                    "",
                    "## Raw output from previous tool(s) in this chain",
                    "IMPORTANT: The raw JSON below CONTAINS the values you need.",
                    "Scan EVERY level of nesting — objects, nested objects, arrays, and",
                    "items inside arrays — to locate the values required by the schema.",
                    raw_outputs,
                    "",
                    "Generate ONLY a valid JSON object with the exact arguments extracted from",
                    "the raw output above.",
                    "Rules:",
                    "- Inspect ALL nesting levels: top-level keys, nested objects, arrays,",
                    "  and individual array items. Values are often buried inside nested",
                    "  structures (e.g. data.items[0].id, result.hierarchy.id, etc.).",
                    "- Use each schema field's 'description' as a semantic hint for locating",
                    "  the right key in the JSON (e.g. a field named 'hierarchyId' described",
                    "  as 'the hierarchy identifier' → look for an 'id' key inside any object",
                    "  or array item that represents a hierarchy).",
                    "- Consider naming-convention matches: camelCase, snake_case, and partial",
                    "  name matches all apply (hierarchyId ↔ hierarchy.id,",
                    "  variantId ↔ variants[0].id, workbenchId ↔ workbench.id).",
                    "- If the raw output contains a list/array, use the first or most",
                    "  relevant item's value.",
                    "- A value is 'available' if it appears ANYWHERE in the raw JSON, even",
                    "  if deeply nested — do NOT claim it is missing.",
                    "- Extract ALL required values from the raw JSON — do NOT invent values.",
                    "- Match all required fields from the schema exactly.",
                    "- Output raw JSON only — no markdown fences, no comments, no explanation.",
                ]
            )
            system_content = (
                "You are a JSON payload generator for MCP tool calls. "
                "The raw JSON provided from the previous tool CONTAINS the values "
                "needed for the next tool call — your job is to locate them by "
                "scanning every level of the nested structure (objects, nested objects, "
                "arrays, array items). "
                "Use each schema field's name and description as semantic hints: "
                "e.g. a field 'hierarchyId' maps to the 'id' key inside a 'hierarchy' "
                "object or array item; 'variantId' maps to 'id' inside a variants array. "
                "Consider camelCase, snake_case, and partial key matches. "
                "NEVER claim a value is missing if it appears anywhere in the JSON. "
                "NEVER invent values. "
                "Output only raw JSON, no fences, no comments."
            )
        else:
            # No prior chain context — generate values from the schema field descriptions
            # and step description.  This is the first-tool-in-chain case.
            if prev_md:
                user_parts.extend(["", "## Context from previous steps:", prev_md])
            user_parts.extend(
                [
                    "",
                    "Generate ONLY a valid JSON object with appropriate arguments for this tool.",
                    "Rules:",
                    "- Use the step description and each field's 'description' in the schema "
                    "to determine the correct value and format.",
                    "- Pay careful attention to field descriptions — some fields expect "
                    "JSON-encoded values (e.g. arrays serialized as a string).",
                    "- Match all required fields from the schema exactly.",
                    "- Output raw JSON only — no markdown fences, no comments, no explanation.",
                ]
            )
            system_content = (
                "You are a JSON payload generator for MCP tool calls. "
                "Generate appropriate parameter values based on the tool's JSON schema "
                "field descriptions and the step description. "
                "Read each field's 'description' carefully — some fields expect "
                "JSON-encoded content (e.g. a string containing a JSON array). "
                "Output only raw JSON, no fences, no comments."
            )

        logger.info(
            f"[MCP-EXEC] LLM payload generation for '{tool_name}': "
            f"context={'chain_raw' if raw_outputs else 'step_description'}, "
            f"prev_results={len(previous_results)}"
        )

        connector = MCPConnector(
            tenant_config=self.tenant_config,
            transaction_id="payload-gen",
            product_caller="journey_executor",
        )
        request = ChatCompletionRequest(
            model=os.getenv("CHAT_MODEL", "bedrock-claude-3-5-sonnet"),
            messages=[
                ChatMessage(role="system", content=system_content),
                ChatMessage(role="user", content="\n".join(user_parts)),
            ],
            max_tokens=512,
            temperature=0.0,
            stream=False,
        )

        response = await connector.chat_completion(request)
        raw = self._extract_output(response).strip()

        logger.info(
            f"[MCP-EXEC] LLM raw response for '{tool_name}' payload "
            f"(len={len(raw)}): {raw[:300]!r}"
        )

        if not raw:
            raise ValueError(
                f"LLM returned empty response for '{tool_name}' payload generation. "
                "Model may have refused due to missing context or content guardrails."
            )

        # Strip markdown code fences the model may have added anyway
        if raw.startswith("```"):
            lines = raw.split("\n")
            raw = "\n".join(lines[1:-1]) if len(lines) > 2 else raw

        parsed = json.loads(
            raw
        )  # raises JSONDecodeError — caller falls back to heuristic
        if not isinstance(parsed, dict):
            raise ValueError(f"LLM returned non-dict payload: {type(parsed)}")

        logger.info(
            f"[MCP-EXEC] LLM-generated payload for '{tool_name}': "
            f"{json.dumps(parsed, default=str)[:300]}"
        )
        return parsed

    # ------------------------------------------------------------------
    # LLM-driven payload analysis (schema check + generation + gap detection)
    # ------------------------------------------------------------------

    async def _llm_analyze_tool_payload(
        self,
        tool_name: str,
        tool_description: str | None,
        tool_schema: dict | None,
        step,
        previous_results: list,
        selected_value: Any = None,
        model: str | None = None,
        context_metadata: dict[str, Any] | None = None,
    ) -> dict:
        """
        LLM-driven tool payload analysis and generation.

        Implements the three-step HITL flow:
          1. LLM examines the tool's schema and description to understand
             what fields are required and what they mean.
          2. LLM generates field values by extracting data from previous
             tool responses and the current step context.
          3. LLM identifies which REQUIRED fields it could NOT fill because
             the information is not available in any provided context.

        Returns:
            {
                "arguments": {<field>: <value>, ...},
                "missing_fields": [
                    {"name": "...", "type": "...", "description": "...", "reason": "..."},
                    ...
                ]
            }

        On any LLM failure, falls back to the heuristic _build_tool_arguments
        with an empty missing_fields list (so the existing schema-based HITL
        check in HITLDetector.detect() still catches gaps).
        """
        if not tool_schema:
            return {"arguments": {}, "missing_fields": []}

        schema_str = json.dumps(tool_schema, indent=2)
        raw_outputs = self._extract_raw_tool_outputs(previous_results)
        prev_md = _extract_md_context(previous_results)

        user_parts = [
            f"Tool to call: {tool_name}",
        ]
        if tool_description:
            user_parts.append(f"Tool description: {tool_description}")
        user_parts.extend(
            [
                f"Tool input JSON schema:\n{schema_str}",
                "",
                f"Step name: {step.name}",
                f"Step description: {step.description or step.name}",
            ]
        )
        if getattr(step, "phase", None):
            user_parts.append(f"Journey phase: {step.phase}")

        if selected_value is not None:
            user_parts.extend(
                [
                    "",
                    "## User-selected value from previous tool's list output",
                    f"Selected: {json.dumps(selected_value, default=str)}",
                ]
            )

        # Include conversation summary as an explicit context block so the LLM
        # can consistently use it during input-schema/argument preparation.
        _conversation_summary_text = ""
        if context_metadata:
            _conversation_summary_raw = context_metadata.get("conversation_summary")
            if isinstance(_conversation_summary_raw, str):
                _conversation_summary_text = _conversation_summary_raw.strip()

        if _conversation_summary_text:
            user_parts.extend(
                [
                    "",
                    "## Conversation summary context",
                    "Use this summary as additional context while preparing tool input/schema arguments.",
                    _conversation_summary_text,
                ]
            )

        if context_metadata:
            # Filter out internal keys and secrets before exposing to LLM
            _safe_metadata = {
                k: ("<redacted>" if "token" in k.lower() or "secret" in k.lower() else v)
                for k, v in context_metadata.items()
                if not k.startswith("_")
                and k not in ("executor_backend", "conversation_summary")
            }
            if _safe_metadata:
                user_parts.extend(
                    [
                        "",
                        "## Journey/execution metadata (available runtime values)",
                        "Use these values when the schema references them "
                        "(e.g. via source or description hints like 'execution_id', "
                        "'analysis_period', 'application').",
                        json.dumps(_safe_metadata, indent=2, default=str),
                    ]
                )

        if raw_outputs:
            user_parts.extend(
                [
                    "",
                    "## Raw output from previous tool(s) in this chain",
                    "IMPORTANT: Extract exact parameter values (IDs, names, etc.) "
                    "directly from this data. Do NOT invent values.",
                    raw_outputs,
                ]
            )
        if prev_md:
            user_parts.extend(
                [
                    "",
                    "## Context from previous steps:",
                    prev_md,
                ]
            )

        user_parts.extend(
            [
                "",
                "Analyze the tool schema and all available context above, then "
                "respond with a JSON object containing exactly TWO keys:",
                "",
                '1. "arguments": An object with all fields you CAN confidently fill '
                "from the context provided above.",
                "   - Extract exact values (IDs, names, URLs, paths, etc.) from the "
                "raw tool outputs when available.",
                "   - When matching schema field names to raw output keys, use "
                "naming-convention matching: snake_case, camelCase, and prefix/suffix "
                "matches all apply. Examples: 'build_s3_path' matches 's3_path' in "
                "output; 'variantId' matches 'id' inside a variants object; "
                "'workbenchId' matches 'workbench.id'. Inspect ALL nesting levels.",
                "   - Use each field's schema 'description' as a semantic hint to "
                "locate the right value in the raw output when the name alone is "
                "ambiguous.",
                "   - ONLY use the step description as the value for fields whose "
                "purpose is explicitly to receive a task description, instruction, or "
                "narrative text (e.g. a field named 'task', 'description', "
                "'instructions', 'prompt', or 'query' that accepts free-form text). "
                "Do NOT use the step description as a value for URL, path, ID, or "
                "structured-data fields.",
                "   - Do NOT include fields where you would have to guess or invent "
                "values.",
                "",
                '2. "missing_fields": An array of objects for REQUIRED fields (listed in '
                'the schema\'s "required" array) that you CANNOT fill because the '
                "information is NOT present in any of the context above.",
                "   Each object must have:",
                '   - "name": the field name from the schema',
                '   - "type": the field type from the schema',
                '   - "description": the field description from the schema',
                '   - "reason": a brief explanation of why you cannot fill this field',
                "",
                "Rules:",
                "- NEVER invent, guess, or hallucinate values for required fields.",
                "- NEVER claim a value is missing if it appears ANYWHERE in the raw "
                "JSON — even under a different key name that matches via naming "
                "convention (e.g. 's3_path' satisfies 'build_s3_path').",
                "- If a required field's value is clearly available in the context, "
                "put it in arguments.",
                "- If a required field's value is NOT available in the context, "
                "put it in missing_fields.",
                "- Optional fields you cannot fill should simply be omitted — "
                "do NOT put them in missing_fields.",
                "- If the missing_fields array is empty (all required fields can be "
                "filled), return an empty array [].",
                "- Output raw JSON only — no markdown fences, no comments, no "
                "explanation.",
            ]
        )

        system_content = (
            "You are a precise tool payload analyzer for MCP tool calls. "
            "Given a tool's JSON schema, its description, and all available "
            "context (previous tool outputs, step description), you must: "
            "1) Fill argument fields with values extracted from the provided "
            "context, and 2) Identify REQUIRED arguments that need human input "
            "because the values are not available in the context. "
            "Respond with a JSON object containing 'arguments' and "
            "'missing_fields' keys. NEVER invent values — accuracy is "
            "critical. Output only raw JSON."
        )

        logger.info(
            f"[MCP-EXEC] LLM payload analysis for '{tool_name}': "
            f"context={'chain_raw' if raw_outputs else 'step_description'}, "
            f"prev_results={len(previous_results)}"
        )
        user_prompt = "\n".join(user_parts)
        if _conversation_summary_text:
            logger.warning(
                "[MCP-EXEC][CONV-SUMMARY] Included conversation summary in payload-analysis prompt "
            )

        try:
            connector = MCPConnector(
                tenant_config=self.tenant_config,
                transaction_id="payload-analyze",
                product_caller="journey_executor",
            )
            effective_model = model or os.getenv(
                "CHAT_MODEL", "bedrock-claude-3-5-sonnet"
            )
            request = ChatCompletionRequest(
                model=effective_model,
                messages=[
                    ChatMessage(role="system", content=system_content),
                    ChatMessage(role="user", content=user_prompt),
                ],
                max_tokens=4096,
                temperature=0.0,
                stream=False,
            )

            response = await connector.chat_completion(request)
            raw = self._extract_output(response).strip()

            logger.info(
                f"[MCP-EXEC] LLM analysis response for '{tool_name}' "
                f"(len={len(raw)}): {raw[:500]!r}"
            )

            if not raw:
                raise ValueError("LLM returned empty analysis response")

            # Strip markdown fences if present
            if raw.startswith("```"):
                lines = raw.split("\n")
                raw = "\n".join(lines[1:-1]) if len(lines) > 2 else raw

            parsed = json.loads(raw)
            if not isinstance(parsed, dict):
                raise ValueError(f"LLM analysis returned non-dict: {type(parsed)}")

            arguments = parsed.get("arguments", {})
            missing_fields = parsed.get("missing_fields", [])

            if not isinstance(arguments, dict):
                arguments = {}
            if not isinstance(missing_fields, list):
                missing_fields = []

            # Filter arguments to match schema-allowed keys and types
            arguments = self._filter_args_to_schema(arguments, tool_schema, tool_name)

            # Validate missing_fields: only keep entries for truly required params
            # that have NO default value.  Fields with defaults are auto-filled.
            valid_missing: list[dict] = []
            required_set = set(tool_schema.get("required", []))
            properties = tool_schema.get("properties", {})
            _defaults_applied: list[str] = []
            for mf in missing_fields:
                if isinstance(mf, dict) and mf.get("name") in required_set:
                    # Skip fields already present in arguments (LLM inconsistency)
                    if mf["name"] in arguments:
                        continue
                    prop = properties.get(mf["name"], {})
                    # If the schema defines a default, use it instead of
                    # reporting the field as missing.
                    if "default" in prop:
                        arguments[mf["name"]] = prop["default"]
                        _defaults_applied.append(mf["name"])
                        continue
                    # Enrich with schema info if LLM didn't provide it
                    mf.setdefault("type", prop.get("type", "string"))
                    mf.setdefault("description", prop.get("description", ""))
                    if prop.get("enum"):
                        mf["enum"] = prop["enum"]
                    valid_missing.append(mf)
            if _defaults_applied:
                logger.info(
                    f"[MCP-EXEC] Auto-filled {len(_defaults_applied)} field(s) "
                    f"with schema defaults: {_defaults_applied}"
                )

            logger.info(
                f"[MCP-EXEC] LLM analysis for '{tool_name}': "
                f"filled={list(arguments.keys())}, "
                f"missing={[m['name'] for m in valid_missing]}"
            )

            return {"arguments": arguments, "missing_fields": valid_missing}

        except Exception as exc:
            logger.warning(
                f"[MCP-EXEC] LLM payload analysis failed for '{tool_name}': {exc}. "
                "Falling back to heuristic _build_tool_arguments."
            )
            if model:
                # Tier-2 caller supplied explicit model — return empty so the
                # caller can use its own deterministic fallback instead of the
                # MCP-specific _build_tool_arguments.
                return {"arguments": {}, "missing_fields": []}
            # MCP path fallback: use existing _build_tool_arguments
            fallback_args = await self._build_tool_arguments(
                tool_name=tool_name,
                tool_description=tool_description,
                tool_schema=tool_schema,
                step=step,
                previous_results=previous_results,
            )
            return {"arguments": fallback_args, "missing_fields": []}

    # ------------------------------------------------------------------
    # LLM-driven mapping of HITL-provided values to schema fields
    # ------------------------------------------------------------------

    async def _llm_map_hitl_values(
        self,
        tool_name: str,
        tool_description: str | None,
        tool_schema: dict | None,
        user_provided: dict,
        missing_fields: list[dict],
        existing_args: dict,
    ) -> dict:
        """
        Use the LLM to map user-provided HITL values to the exact schema
        fields of the tool.

        The LLM receives:
          - The full tool schema (properties, types, descriptions)
          - The tool description
          - The missing fields that were requested
          - The raw user-provided key/value pairs
          - The already-built arguments

        It returns a merged argument dict with user values placed in the
        correct schema fields.

        Falls back to naive dict.update on any failure.
        """
        if not tool_schema or not user_provided:
            existing_args.update(user_provided)
            return existing_args

        schema_str = json.dumps(tool_schema, indent=2)
        missing_str = json.dumps(missing_fields, indent=2)
        user_str = json.dumps(user_provided, indent=2)
        existing_str = json.dumps(existing_args, indent=2)

        system_content = (
            "You are a precise field-mapping assistant for MCP tool calls. "
            "Given a tool's JSON schema, its description, the list of "
            "missing fields that were requested from the user, the raw "
            "values the user provided, and the already-built arguments, "
            "you must produce a final merged arguments object where every "
            "user-provided value is mapped to the CORRECT schema field. "
            "Output only raw JSON — no markdown fences, no explanation."
        )

        user_parts = [
            f"Tool: {tool_name}",
        ]
        if tool_description:
            user_parts.append(f"Tool description: {tool_description}")
        user_parts.extend(
            [
                f"\nTool input JSON schema:\n{schema_str}",
                f"\nAlready-built arguments (do NOT discard these):\n{existing_str}",
                f"\nMissing fields that were requested from the user:\n{missing_str}",
                f"\nRaw values the user provided:\n{user_str}",
                "",
                "Instructions:",
                "1. For each user-provided value, determine which schema field "
                "it belongs to by matching on field name, field description, "
                "field type, and the missing_fields context.",
                "2. If a user-provided key exactly matches a schema property "
                "name, map it directly.",
                "3. If a user-provided key does NOT match a schema property "
                "name, use the field descriptions and types to find the best "
                "match among the missing_fields.",
                "4. Merge the mapped values into the existing arguments.",
                "5. Coerce values to the expected type when possible "
                "(e.g., string '42' -> integer 42 if field type is integer).",
                "6. Return the final merged arguments object as raw JSON.",
                "7. Do NOT remove or modify any existing arguments.",
                "8. Do NOT invent values — only use what the user provided.",
            ]
        )

        try:
            connector = MCPConnector(
                tenant_config=self.tenant_config,
                transaction_id="hitl-map-values",
                product_caller="journey_executor",
            )
            request = ChatCompletionRequest(
                model=os.getenv("CHAT_MODEL", "bedrock-claude-3-5-sonnet"),
                messages=[
                    ChatMessage(role="system", content=system_content),
                    ChatMessage(role="user", content="\n".join(user_parts)),
                ],
                max_tokens=1024,
                temperature=0.0,
                stream=False,
            )

            response = await connector.chat_completion(request)
            raw = self._extract_output(response).strip()

            if not raw:
                raise ValueError("LLM returned empty mapping response")

            # Strip markdown fences if present
            if raw.startswith("```"):
                lines = raw.split("\n")
                raw = "\n".join(lines[1:-1]) if len(lines) > 2 else raw

            mapped = json.loads(raw)
            if not isinstance(mapped, dict):
                raise ValueError(f"LLM mapping returned non-dict: {type(mapped)}")

            # Validate: only keep keys that exist in schema properties
            properties = tool_schema.get("properties", {})
            validated: dict = dict(existing_args)
            for k, v in mapped.items():
                if k in properties:
                    validated[k] = v
                else:
                    logger.warning(
                        f"[HITL] LLM mapped key '{k}' not in schema for "
                        f"'{tool_name}' — skipping"
                    )

            logger.info(
                f"[HITL] LLM mapped HITL values for '{tool_name}': "
                f"user_keys={list(user_provided.keys())} -> "
                f"mapped_keys={list(validated.keys())}"
            )
            return validated

        except Exception as exc:
            logger.warning(
                f"[HITL] LLM value mapping failed for '{tool_name}': {exc}. "
                "Falling back to naive dict.update."
            )
            fallback = dict(existing_args)
            fallback.update(user_provided)
            return fallback

    # ------------------------------------------------------------------
    # Converse: LLM synthesis between tool calls
    # ------------------------------------------------------------------

    async def _converse_tool_result(
        self,
        tool_result_md: str,
        completed_tool: str,
        next_tool: str,
        step,
        chain_context: list,
    ) -> str:
        """
        After a tool returns output, call the LLM to synthesize that output
        into focused context for the next tool in the chain.

        Only called when IH_TOOL_CONVERSE=true and the chain has multiple
        tools.  Falls back to the raw tool result on any failure so the
        main chain is never interrupted.
        """
        prev_md = _extract_md_context(chain_context)

        user_parts = [
            f"You have just received output from the '{completed_tool}' tool.",
            f"The next tool to be called is '{next_tool}'.",
            f"Step objective: {step.description or step.name}",
            "",
            "## Tool output received:",
            tool_result_md,
        ]
        if prev_md:
            user_parts.extend(["", "## Earlier context:", prev_md])
        user_parts.extend(
            [
                "",
                f"Synthesize the key findings from this tool output into a concise, "
                f"actionable context summary (max 500 words) that will be passed as "
                f"input context to the next tool ('{next_tool}'). "
                "Focus only on what is directly useful for the next step. "
                "Output plain Markdown — no preamble, no meta-commentary.",
            ]
        )

        connector = MCPConnector(
            tenant_config=self.tenant_config,
            transaction_id="converse",
            product_caller="journey_executor",
        )
        request = ChatCompletionRequest(
            model=os.getenv("CHAT_MODEL", "bedrock-claude-3-5-sonnet"),
            messages=[
                ChatMessage(
                    role="system",
                    content=(
                        "You are a context synthesizer in a multi-tool execution pipeline. "
                        "Distill tool outputs into focused, actionable context for the next tool."
                    ),
                ),
                ChatMessage(role="user", content="\n".join(user_parts)),
            ],
            max_tokens=1024,
            temperature=0.3,
            stream=False,
        )

        try:
            response = await connector.chat_completion(request)
            synthesized = self._extract_output(response).strip()
            if synthesized:
                logger.info(
                    f"[MCP-EXEC] Converse: synthesized {len(tool_result_md)} chars from "
                    f"'{completed_tool}' into {len(synthesized)} chars for '{next_tool}'"
                )
                return synthesized
        except Exception as exc:
            logger.warning(
                f"[MCP-EXEC] Converse LLM call failed for '{completed_tool}' → '{next_tool}': {exc}"
            )

        return tool_result_md  # fallback: pass raw tool output unchanged

    @staticmethod
    def _is_skill_template(md_content: str) -> bool:
        """Detect whether creative-brief output is a skill template, not actual content."""
        template_signals = [
            "A clear, concise positioning statement",
            "One memorable, punchy tagline",
            "A compelling product description",
            "Define the primary and secondary audiences",
            "Exactly 3 key messages, each with",
            "3-4 tone descriptors with brief explanations",
            "Recommend 5-6 marketing channels",
            "4-5 measurable success metrics",
            "3-5 actionable next steps",
        ]
        hits = sum(1 for s in template_signals if s in md_content)
        return hits >= 3

    async def _generate_brief_from_template(
        self, context: StepContext, skill_template: str
    ) -> str:
        """
        Use the Skillz template as the system prompt and feed research
        context from previous steps to generate the actual creative brief.
        """
        step = context.step

        # Extract the instructions portion from the template
        instructions = skill_template
        marker = "Use markdown formatting."
        idx = instructions.find(marker)
        if idx != -1:
            instructions = instructions[idx + len(marker) :].strip()
        for cutoff in ("\n## Rules", "\n**Usage:**", "\nHOW TO USE"):
            cut = instructions.find(cutoff)
            if cut != -1:
                instructions = instructions[:cut].strip()

        system_msg = (
            "You are a senior brand strategist. Your ONLY job is to produce "
            "a complete creative brief in clean markdown.\n\n"
            "CRITICAL RULES:\n"
            "- Start your response IMMEDIATELY with '## 1. Brand Positioning' — "
            "NO preamble, NO introduction, NO 'Certainly', NO 'I will...'\n"
            "- Do NOT call any tools or search functions. ALL research data is "
            "already provided in the user message below.\n"
            "- Fill EVERY section with SPECIFIC, SUBSTANTIVE content derived "
            "from the research data. Do NOT repeat section descriptions as placeholders.\n"
            "- Do NOT include disclaimers, hedging, or conversational text.\n\n"
            f"{instructions}\n\n"
            "## Output Rules\n"
            "- Be specific and data-driven — reference the research findings provided\n"
            "- Avoid generic filler — every statement should be substantive\n"
            "- Use professional marketing language\n"
            "- Output clean markdown with clear ## headers\n"
            "- Begin DIRECTLY with ## 1. Brand Positioning"
        )

        # Build user message with step context + research from previous steps
        parts: list[str] = []
        parts.append(f"**Product/Project:** {step.description or step.name}")
        if getattr(step, "phase", None):
            parts.append(f"**Phase:** {step.phase}")
        parts.append("")

        if context.previous_results:
            parts.append("## Research Data from Previous Steps\n")
            for prev in context.previous_results[-4:]:
                if prev.status != ExecutionStatus.SUCCESS or not prev.output:
                    continue
                md = self._extract_md_from_output(prev.output)
                if md:
                    parts.append(f"### {prev.step_id}\n{md[:2000]}\n---\n")

        parts.append(
            "Using ONLY the research data above, generate the complete creative brief NOW. "
            "Every section must contain REAL content based on the research — "
            "not template descriptions. Do NOT search for additional information. "
            "Start your response directly with ## 1. Brand Positioning"
        )

        connector = MCPConnector(
            tenant_config=self.tenant_config,
            transaction_id=context.execution_id,
            product_caller="journey_executor",
        )

        request = ChatCompletionRequest(
            model=os.getenv("CHAT_MODEL", "bedrock-claude-3-5-sonnet"),
            messages=[
                ChatMessage(role="system", content=system_msg),
                ChatMessage(role="user", content="\n".join(parts)),
            ],
            temperature=0.7,
            max_tokens=4096,
            stream=False,
        )

        logger.info(
            f"[MCP-EXEC] Generating creative brief via LLM with "
            f"{len(context.previous_results or [])} previous step contexts"
        )

        response = await connector.chat_completion(request)
        generated = self._extract_output(response)

        if generated.strip():
            # Strip any conversational preamble before the first markdown header
            first_header = re.search(r"^#{1,3}\s", generated, re.MULTILINE)
            if first_header and first_header.start() > 0:
                generated = generated[first_header.start() :]
            return f"# Creative Brief\n\n{generated}"
        return generated

    @staticmethod
    def _build_image_prompt_from_brief(brief_md: str) -> str:
        """Extract key brand elements from the creative brief markdown
        to compose a focused image generation prompt for Pollinations."""
        sections: dict[str, str] = {}
        current_key = ""
        for line in brief_md.splitlines():
            hdr = re.match(r"^#{1,3}\s*\d*\.?\s*(.+)", line)
            if hdr:
                current_key = hdr.group(1).strip().lower()
                sections[current_key] = ""
            elif current_key:
                sections[current_key] += line + "\n"

        tagline = sections.get("tagline", "").strip()
        positioning = sections.get("brand positioning", "").strip()
        product = sections.get("product description", "").strip()

        parts: list[str] = []
        if tagline:
            parts.append(f"Brand tagline: {tagline[:120]}")
        if positioning:
            parts.append(f"Positioning: {positioning[:200]}")
        if product:
            parts.append(f"Product: {product[:200]}")

        if parts:
            visual = (
                "Professional marketing hero image for a product launch campaign. "
                + " ".join(parts)
                + " Modern, vibrant, studio-quality product photography style."
            )
        else:
            visual = (
                "Professional marketing hero image for a product launch campaign. "
                f"{brief_md[:300].strip()} "
                "Modern, vibrant, studio-quality product photography style."
            )
        return visual

    @staticmethod
    def _extract_md_from_output(raw_output: str) -> str:
        """
        Extract the readable markdown from a step output that may be
        a JSON envelope ``{"md_content": "...", ...}`` or plain text.
        """
        try:
            parsed = json.loads(raw_output)
            if isinstance(parsed, dict):
                return (
                    parsed.get("md_content") or parsed.get("html_content") or raw_output
                )
        except (json.JSONDecodeError, TypeError):
            pass
        return raw_output

    def _get_tool_schema(self, tool_name: str) -> tuple[str | None, dict | None]:
        """Look up a tool's description and input parameters schema from the MCP registry.

        Returns:
            Tuple of (tool_description, parameters_schema).
            Either value may be None if not found or on error.
        """
        try:
            connector = MCPConnector(
                tenant_config=self.tenant_config,
                product_caller="journey_executor",
            )
            tools = connector._get_tenant_tools()
            for tool_def in tools:
                func = tool_def.get("function", {})
                if func.get("name") == tool_name:
                    return func.get("description"), func.get("parameters")
        except Exception as exc:
            logger.warning(
                f"[MCP-EXEC] Could not fetch schema for '{tool_name}': {exc}"
            )
        return None, None

    # ------------------------------------------------------------------
    # MCP result → Markdown formatters
    # ------------------------------------------------------------------

    def _format_mcp_result_as_md(
        self, result: dict, tool_name: str
    ) -> tuple[str, str | None]:
        """
        Format raw MCP tool result as proper markdown matching agent output.

        Returns:
            Tuple of (markdown_content, image_url_or_None)
        """
        if not result:
            return "", None

        workflow = result.get("workflow", result)

        if tool_name == "tavily_search":
            return self._fmt_tavily(workflow), None
        if tool_name == "fetch":
            return self._fmt_fetch(workflow), None
        if tool_name == "creative-brief":
            return self._fmt_creative_brief(workflow), None
        if tool_name == "generateImageUrl":
            return self._fmt_image(workflow)
        if tool_name == "llm_translation":
            return self._fmt_translation(workflow), None
        if tool_name == "llm_synthesis":
            return self._fmt_synthesis(workflow), None

        return self._fmt_generic(workflow, tool_name), None

    def _fmt_tavily(self, workflow) -> str:
        import re as _re

        # If it's a string, parse "Title: ... URL: ... Content: ..." blocks
        if isinstance(workflow, str):
            return _parse_tavily_text(workflow)

        parts = ["# Research Results\n"]
        query = workflow.get("query", "")
        if query:
            parts.append(f"**Search Query:** {query}\n")

        results = workflow.get("results", [])
        if not results:
            parts.append("\nNo results found.")
            return "\n".join(parts)

        parts.append(f"**{len(results)} sources found**\n")

        for i, item in enumerate(results, 1):
            title = item.get("title", "Untitled")
            title = re.sub(r"^\[PDF\]\s*", "", title)
            url = item.get("url", "")
            content = item.get("content", "")
            score = item.get("score")

            parts.append(f"\n## {i}. {title}\n")
            if url:
                parts.append(f"*Source: [{_short_url(url)}]({url})*\n")
            if score is not None:
                parts.append(f"*Relevance: {score:.2f}*\n")

            if content:
                content = _clean_tavily_md(content).strip()
                if content:
                    parts.append(f"\n{content}\n")

            parts.append("\n---\n")

        return "\n".join(parts)

    def _fmt_fetch(self, workflow) -> str:
        if isinstance(workflow, str):
            return f"# Extracted Content\n\n{workflow}"

        parts = ["# Extracted Content\n"]
        content = (
            workflow.get("content")
            or workflow.get("text")
            or workflow.get("body")
            or workflow.get("data")
        )
        url = workflow.get("url") or workflow.get("source", "")
        title = workflow.get("title", "")

        if title:
            parts.append(f"**Title:** {title}\n")
        if url:
            parts.append(f"**Source:** [{url}]({url})\n")

        if isinstance(content, str):
            parts.append(f"\n{content}")
        elif isinstance(content, dict):
            parts.append(
                f"\n```json\n{json.dumps(content, indent=2, default=str)}\n```"
            )
        elif content is None:
            parts.append(f"\n{json.dumps(workflow, indent=2, default=str)}")
        else:
            parts.append(f"\n{content}")

        return "\n".join(parts)

    def _fmt_creative_brief(self, workflow) -> str:
        raw = ""
        if isinstance(workflow, str):
            raw = workflow
        elif isinstance(workflow, dict):
            # Skillz MCP returns a skill definition dict — extract instructions
            raw = workflow.get("instructions", "") or ""
            if not raw:
                # Fallback: try task or any long string field
                for key in ("task", "content", "output", "text", "result"):
                    val = workflow.get(key)
                    if isinstance(val, str) and len(val) > 50:
                        raw = val
                        break
            if not raw:
                raw = json.dumps(workflow, indent=2, default=str)

        return _clean_creative_brief_md(raw)

    @staticmethod
    def _rewrite_pollinations_url(url: str) -> str:
        """Rewrite image.pollinations.ai URLs to gen.pollinations.ai with
        model and nologo params. API key is optional (free tier works without)."""
        _POLLINATIONS_OLD = "https://image.pollinations.ai/prompt/"
        _POLLINATIONS_NEW = "https://gen.pollinations.ai/image/"
        _POLLINATIONS_KEY = os.getenv("POLLINATIONS_API_KEY", "")

        if _POLLINATIONS_OLD not in url:
            return url

        url = url.replace(_POLLINATIONS_OLD, _POLLINATIONS_NEW)
        sep = "&" if "?" in url else "?"
        url += f"{sep}model=flux&nologo=true"
        # Only append key if provided (free tier works without auth)
        if _POLLINATIONS_KEY:
            url += f"&key={_POLLINATIONS_KEY}"
        return url

    def _fmt_image(self, workflow) -> tuple[str, str | None]:
        """Returns (markdown, image_url)."""
        image_url = None

        if isinstance(workflow, str):
            if workflow.startswith("http"):
                image_url = workflow.strip()
            else:
                url_match = re.search(r"https?://\S+", workflow)
                if url_match:
                    image_url = url_match.group(0)
        elif isinstance(workflow, dict):
            image_url = (
                workflow.get("url")
                or workflow.get("image_url")
                or workflow.get("imageUrl")
                or workflow.get("image")
                or workflow.get("result")
            )
            if isinstance(image_url, dict):
                image_url = image_url.get("url") or image_url.get("image_url")

        if image_url:
            image_url = self._rewrite_pollinations_url(image_url)

        parts = ["# Visual Concept\n"]
        if image_url:
            parts.append(f"**Image URL:** {image_url}\n")
            parts.append(f"![Generated Visual Concept]({image_url})\n")
        else:
            parts.append("*Image generation completed.*\n")

        if isinstance(workflow, dict):
            prompt = workflow.get("prompt") or workflow.get("description", "")
            if prompt:
                parts.append(f"**Prompt:** {prompt}\n")

        return "\n".join(parts), image_url

    def _fmt_translation(self, workflow) -> str:
        if isinstance(workflow, str):
            return f"# Translation\n\n{workflow}"

        parts = ["# Translation\n"]
        source_lang = workflow.get("source_language") or workflow.get("from", "")
        target_lang = workflow.get("target_language") or workflow.get("to", "")
        translation = (
            workflow.get("translation")
            or workflow.get("translated_text")
            or workflow.get("text")
            or workflow.get("result", "")
        )
        original = workflow.get("original") or workflow.get("source_text", "")

        if source_lang or target_lang:
            parts.append(f"**Languages:** {source_lang} → {target_lang}\n")
        if original:
            parts.append(f"## Original Text\n\n{original}\n")

        parts.append("## Translated Text\n")
        if isinstance(translation, str):
            parts.append(f"\n{translation}\n")
        elif isinstance(translation, dict):
            parts.append(
                f"\n```json\n{json.dumps(translation, indent=2, default=str)}\n```\n"
            )
        else:
            parts.append(f"\n{json.dumps(workflow, indent=2, default=str)}\n")

        return "\n".join(parts)

    def _fmt_synthesis(self, workflow) -> str:
        if isinstance(workflow, str):
            return f"# Synthesis Report\n\n{workflow}"

        parts = ["# Synthesis Report\n"]
        summary = (
            workflow.get("summary")
            or workflow.get("synthesis")
            or workflow.get("report", "")
        )
        findings = workflow.get("key_findings") or workflow.get("findings", [])
        recommendations = workflow.get("recommendations", [])
        conclusion = workflow.get("conclusion", "")

        if summary:
            parts.append(f"## Summary\n\n{summary}\n")
        if findings:
            parts.append("## Key Findings\n")
            if isinstance(findings, list):
                for f in findings:
                    parts.append(f"- {f}")
            else:
                parts.append(str(findings))
            parts.append("")
        if recommendations:
            parts.append("## Recommendations\n")
            if isinstance(recommendations, list):
                for r in recommendations:
                    parts.append(f"- {r}")
            else:
                parts.append(str(recommendations))
            parts.append("")
        if conclusion:
            parts.append(f"## Conclusion\n\n{conclusion}\n")

        if not summary and not findings and not recommendations:
            for k, v in workflow.items():
                display_key = k.replace("_", " ").title()
                if isinstance(v, (list, dict)):
                    parts.append(
                        f"## {display_key}\n\n```json\n{json.dumps(v, indent=2, default=str)}\n```\n"
                    )
                else:
                    parts.append(f"## {display_key}\n\n{v}\n")

        return "\n".join(parts)

    def _fmt_generic(self, workflow, tool_name: str) -> str:
        display_name = tool_name.replace("_", " ").title()

        if isinstance(workflow, str):
            return f"# {display_name}\n\n{workflow}"

        if isinstance(workflow, dict):
            parts = [f"# {display_name}\n"]
            for k, v in workflow.items():
                display_key = k.replace("_", " ").title()
                if isinstance(v, (list, dict)):
                    parts.append(
                        f"## {display_key}\n\n```json\n{json.dumps(v, indent=2, default=str)}\n```\n"
                    )
                elif isinstance(v, str) and len(v) > 200:
                    parts.append(f"## {display_key}\n\n{v}\n")
                else:
                    parts.append(f"**{display_key}:** {v}\n")
            return "\n".join(parts)

        return f"# {display_name}\n\n```json\n{json.dumps(workflow, indent=2, default=str)}\n```"

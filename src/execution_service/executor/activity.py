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

# Import top-level application models
import sys
import time
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any

import requests

# Import executor domain models
from .hitl_detector import HITLDetector, HITLScenario, _schema_has_file_params
from .models import ExecutionStatus, StepContext, StepEvent, StepEventType, StepResult
from .mcp_tool_matcher import MCPToolMatcher, _extract_md_context
from .presigned_url_fetcher import PresignedURLFetcher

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

_RAW_TOOL_CONTEXT_BUDGET_CHARS = 24000
_RAW_TOOL_SECTION_BUDGET_CHARS = 6000
_RAW_TOOL_MIN_SECTION_CHARS = 800
_PAYLOAD_GENERATION_MAX_TOKENS = 1024

# ── Markdown context budgets for previous-step summaries ─────────────────
# Total character budget across all previous steps' markdown context.
_MD_CONTEXT_TOTAL_BUDGET_CHARS = int(
    os.getenv("EXECUTOR_MD_CONTEXT_TOTAL_BUDGET_CHARS", "48000")
)
# Maximum characters kept per individual step output.
_MD_CONTEXT_PER_STEP_CHARS = int(
    os.getenv("EXECUTOR_MD_CONTEXT_PER_STEP_CHARS", "4000")
)


def _smart_trim(text: str, max_chars: int) -> str:
    """Trim text while preserving head and tail to minimise data loss.

    When *text* exceeds *max_chars*, keep the first 60 % and last 40 %
    of the budget so that identifiers / keys at the beginning and
    summaries / conclusions at the end are both retained.  A short
    marker is inserted in the middle to indicate trimmed content.
    """
    if len(text) <= max_chars:
        return text
    marker = "\n...[trimmed %d chars]...\n" % (len(text) - max_chars)
    usable = max_chars - len(marker)
    if usable <= 0:
        return text[:max_chars]
    head = int(usable * 0.6)
    tail = usable - head
    return text[:head] + marker + text[-tail:]
_TOOL_RESULT_SIGNAL_MAX_BYTES = int(
    os.getenv("EXECUTOR_TEMPORAL_TOOL_RESULT_SIGNAL_MAX_BYTES", "1048576")
)
_TOOL_RESULT_SIGNAL_STRING_MAX_CHARS = int(
    os.getenv("EXECUTOR_TEMPORAL_TOOL_RESULT_SIGNAL_STRING_MAX_CHARS", "2400000")
)
_TOOL_RESULT_SIGNAL_OUTPUT_MAX_CHARS = int(
    os.getenv("EXECUTOR_TEMPORAL_TOOL_RESULT_SIGNAL_OUTPUT_MAX_CHARS", "200000")
)
_TOOL_RESULT_SIGNAL_LIST_MAX_ITEMS = int(
    os.getenv("EXECUTOR_TEMPORAL_TOOL_RESULT_SIGNAL_LIST_MAX_ITEMS", "20")
)
_TOOL_RESULT_SIGNAL_CHUNK_MAX_BYTES = int(
    os.getenv("EXECUTOR_TEMPORAL_TOOL_RESULT_SIGNAL_CHUNK_MAX_BYTES", "65536")
)
# Hard cap on the number of signal chunks to prevent storms with huge outputs
_MAX_SIGNAL_CHUNKS = int(os.getenv("EXECUTOR_TEMPORAL_MAX_SIGNAL_CHUNKS", "32"))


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


def _normalize_hitl_suggestions(raw_suggestions: Any) -> list[dict[str, Any]]:
    """Normalize LLM suggestion output into a stable list of suggestion dicts."""
    if not isinstance(raw_suggestions, list):
        return []

    normalized: list[dict[str, Any]] = []
    for item in raw_suggestions:
        if isinstance(item, dict):
            value = item.get("value")
            if value is None:
                continue
            normalized.append(
                {
                    "label": item.get("label") or str(value),
                    "value": value,
                    "reason": item.get("reason", ""),
                }
            )
        elif item is not None:
            normalized.append(
                {
                    "label": str(item),
                    "value": item,
                    "reason": "",
                }
            )

    return normalized


# ── HITL mandate field extraction ────────────────────────────────────────────
# Patterns that identify fields which a tool description explicitly prohibits
# the LLM from auto-filling.  Any field matched here is stripped from the
# LLM-generated arguments and routed to HITL regardless of context.
_HITL_MANDATE_FIELD_PATTERNS: list[re.Pattern] = [
    # "MUST NOT fill in 'FieldName'"
    re.compile(r"(?i)must\s+not\s+fill\s+in\s+'([a-zA-Z_][a-zA-Z0-9_]*)'"),
    # "HITL REQUEST is MANDATORY ... 'FieldName'"
    re.compile(r"(?i)hitl\s+request\s+is\s+mandatory[^.\n]{0,400}?'([a-zA-Z_][a-zA-Z0-9_]*)'"),
    # "user must provide/choose/select 'FieldName'"
    re.compile(r"(?i)user\s+must\s+(?:provide|choose|select)\s+'([a-zA-Z_][a-zA-Z0-9_]*)'"),
    # "'FieldName' ... user must provide/choose/select"
    re.compile(r"'([a-zA-Z_][a-zA-Z0-9_]*)'[^.\n]{0,200}?user\s+must\s+(?:provide|choose|select)", re.IGNORECASE),
    # "ask the user to provide 'FieldName'"
    re.compile(r"(?i)ask\s+the\s+user\s+to\s+provide\s+'([a-zA-Z_][a-zA-Z0-9_]*)'"),
    # "NEVER auto-select/auto-fill/auto-populate 'FieldName'"
    re.compile(r"(?i)never\s+auto[-_]?(?:select|fill|populate)\s+'([a-zA-Z_][a-zA-Z0-9_]*)'"),
    # "pause and ask ... 'FieldName'"
    re.compile(r"(?i)pause\s+and\s+ask[^.\n]{0,200}?'([a-zA-Z_][a-zA-Z0-9_]*)'"),
    # "'FieldName' must be provided by the user / be user-provided"
    re.compile(
        r"'([a-zA-Z_][a-zA-Z0-9_]*)'[^.\n]{0,150}?"
        r"must\s+(?:always\s+)?(?:be\s+)?(?:provided\s+by\s+the\s+user|come\s+from\s+the\s+user|be\s+user[-_]provided)",
        re.IGNORECASE,
    ),
]


def _extract_hitl_required_fields(description: str) -> list[str]:
    """Return field names that a tool description marks as requiring user input.

    Scans for patterns such as "MUST NOT fill in 'FieldName'",
    "HITL REQUEST is MANDATORY ... 'FieldName'", "user must provide 'FieldName'",
    "NEVER auto-select 'FieldName'", etc.

    Fields returned must NEVER be auto-filled by the LLM.  Any value the LLM
    generates for them will be stripped and the field will be forced to HITL.
    """
    if not description:
        return []
    found: set[str] = set()
    for pattern in _HITL_MANDATE_FIELD_PATTERNS:
        for match in pattern.finditer(description):
            found.add(match.group(1))
    return sorted(found)


def _sanitize_tool_payload_for_history(
    payload: Any,
    tool_schema: dict | None,
) -> Any:
    """Remove file/blob content from stored payload history.

    Tool execution should still use the original payload. This helper only
    redacts the copy that is persisted into tool history for later payload
    generation.
    """
    if payload is None:
        return None

    try:
        sanitized = json.loads(json.dumps(payload, default=str, ensure_ascii=False))
    except Exception:
        return None

    if not isinstance(sanitized, dict):
        return sanitized

    file_params = set(_schema_has_file_params(tool_schema or {}))
    if not file_params:
        return sanitized

    for param_name in file_params:
        if param_name in sanitized:
            original_value = sanitized.get(param_name)
            redacted: dict[str, Any] = {
                "_omitted": "file content removed from payload history",
                "parameter": param_name,
            }
            if isinstance(original_value, str):
                redacted["original_length"] = len(original_value)
            sanitized[param_name] = redacted

    return sanitized


def _estimate_json_size_bytes(value: Any) -> int:
    return len(json.dumps(value, default=str, ensure_ascii=False).encode("utf-8"))


def _clip_signal_text(text: str, limit: int) -> str:
    if limit <= 0:
        return ""
    if len(text) <= limit:
        return text
    if limit <= 40:
        return text[:limit]
    head = max(20, int(limit * 0.7))
    tail = max(10, limit - head - 17)
    return f"{text[:head]}\n... [truncated] ...\n{text[-tail:]}"


def _compact_value_for_signal(
    value: Any,
    *,
    max_string_chars: int,
    max_list_items: int,
) -> Any:
    if isinstance(value, str):
        return _clip_signal_text(value, max_string_chars)
    if isinstance(value, list):
        compacted = [
            _compact_value_for_signal(
                item,
                max_string_chars=max_string_chars,
                max_list_items=max_list_items,
            )
            for item in value[:max_list_items]
        ]
        if len(value) > max_list_items:
            compacted.append(f"...[truncated {len(value) - max_list_items} items]")
        return compacted
    if isinstance(value, dict):
        return {
            key: _compact_value_for_signal(
                item,
                max_string_chars=max_string_chars,
                max_list_items=max_list_items,
            )
            for key, item in value.items()
        }
    return value


def _fit_text_chunk_by_bytes(text: str, start: int, max_bytes: int) -> int:
    """Return the exclusive end index for the largest UTF-8 slice under max_bytes."""
    remaining = text[start:]
    if not remaining:
        return start

    low = start + 1
    high = len(text)
    best = low
    while low <= high:
        mid = (low + high) // 2
        chunk = text[start:mid]
        if len(chunk.encode("utf-8")) <= max_bytes:
            best = mid
            low = mid + 1
        else:
            high = mid - 1
    return best


def _build_tool_result_signal_payloads(tool_result_entry: dict[str, Any]) -> list[dict[str, Any]]:
    """Return one or more signal-safe payloads for real-time tool-result updates."""
    signal_payload = dict(tool_result_entry)

    raw_result = signal_payload.get("raw_result")
    if raw_result is not None:
        signal_payload["raw_result"] = _compact_value_for_signal(
            raw_result,
            max_string_chars=_TOOL_RESULT_SIGNAL_STRING_MAX_CHARS,
            max_list_items=_TOOL_RESULT_SIGNAL_LIST_MAX_ITEMS,
        )

    if _estimate_json_size_bytes(signal_payload) <= _TOOL_RESULT_SIGNAL_MAX_BYTES:
        return [signal_payload]

    tool_output = signal_payload.get("tool_output")
    if not isinstance(tool_output, str) or not tool_output:
        fallback_payload = dict(signal_payload)
        fallback_payload.pop("raw_result", None)
        fallback_payload["signal_payload_compacted"] = True
        return [fallback_payload]

    base_payload = {
        key: value
        for key, value in signal_payload.items()
        if key not in {"tool_output", "raw_result"}
    }
    compact_raw_result = signal_payload.get("raw_result")

    chunk_template = {
        **base_payload,
        "signal_type": "tool_result_chunk",
        "signal_payload_chunked": True,
    }

    if compact_raw_result is not None:
        chunk_template["raw_result"] = compact_raw_result
        if _estimate_json_size_bytes({**chunk_template, "tool_output_chunk": "x"}) > _TOOL_RESULT_SIGNAL_CHUNK_MAX_BYTES:
            chunk_template.pop("raw_result", None)

    overhead = _estimate_json_size_bytes({**chunk_template, "tool_output_chunk": ""})
    chunk_budget = min(
        _TOOL_RESULT_SIGNAL_CHUNK_MAX_BYTES,
        _TOOL_RESULT_SIGNAL_MAX_BYTES,
    ) - overhead - 256
    if chunk_budget <= 0:
        fallback_payload = dict(base_payload)
        fallback_payload["tool_output"] = _clip_signal_text(
            tool_output,
            max(1024, _TOOL_RESULT_SIGNAL_OUTPUT_MAX_CHARS // 4),
        )
        fallback_payload["signal_payload_compacted"] = True
        return [fallback_payload]

    # Clip output before chunking to prevent storms with huge tool responses
    if len(tool_output) > _TOOL_RESULT_SIGNAL_OUTPUT_MAX_CHARS:
        tool_output = _clip_signal_text(tool_output, _TOOL_RESULT_SIGNAL_OUTPUT_MAX_CHARS)

    chunks: list[str] = []
    cursor = 0
    while cursor < len(tool_output):
        next_cursor = _fit_text_chunk_by_bytes(tool_output, cursor, chunk_budget)
        if next_cursor <= cursor:
            next_cursor = min(len(tool_output), cursor + max(1, chunk_budget // 4))
        chunks.append(tool_output[cursor:next_cursor])
        cursor = next_cursor

    # Hard cap: merge trailing chunks if we exceed _MAX_SIGNAL_CHUNKS
    if len(chunks) > _MAX_SIGNAL_CHUNKS:
        keep = chunks[:_MAX_SIGNAL_CHUNKS - 1]
        tail = "".join(chunks[_MAX_SIGNAL_CHUNKS - 1:])
        tail = _clip_signal_text(tail, chunk_budget)
        chunks = keep + [tail]

    chunk_count = len(chunks)
    payloads: list[dict[str, Any]] = []
    for chunk_index, chunk_text in enumerate(chunks):
        payload = {
            **chunk_template,
            "chunk_index": chunk_index,
            "chunk_count": chunk_count,
            "tool_output_chunk": chunk_text,
        }
        payloads.append(payload)

    return payloads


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
                "tool_payload_results": [],
                "tool_raw_results": [],
            },
            None,
            None,
        )

    class _ResumePrev:
        def __init__(
            self,
            output: str,
            raw_result: dict | None = None,
            tool_name: str | None = None,
            tool_payload: dict | None = None,
        ):
            self.output = output
            self.raw_result = raw_result
            self.tool_name = tool_name
            self.tool_payload = tool_payload

    md_sections: list[str] = []
    chain_context: list[Any] = []
    tools_executed: list[str] = []
    tool_chain_results: list[dict[str, Any]] = []
    tool_payload_results: list[dict[str, Any]] = []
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
        tool_status = entry.get("tool_status", "success")
        raw_result = entry.get("raw_result") if isinstance(entry.get("raw_result"), dict) else None
        tool_payload = entry.get("tool_payload") if isinstance(entry.get("tool_payload"), dict) else None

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
        if tool_output or raw_result is not None or tool_payload is not None:
            chain_context.append(
                _ResumePrev(
                    tool_output,
                    raw_result=raw_result,
                    tool_name=tool_name,
                    tool_payload=tool_payload,
                )
            )
        if tool_status == "success":
            tools_executed.append(tool_name)
            prev_raw_result = raw_result
        else:
            prev_raw_result = None

        checkpoint_entry = {
            "tool_name": tool_name,
            "tool_index": tool_index,
            "total_tools": entry.get("total_tools", len(tool_chain)),
            "tool_output": tool_output,
            "tool_status": tool_status,
        }
        if tool_payload is not None:
            checkpoint_entry["tool_payload"] = tool_payload
        if entry.get("skip_reason"):
            checkpoint_entry["skip_reason"] = entry.get("skip_reason")
        if entry.get("image_url"):
            checkpoint_entry["image_url"] = entry.get("image_url")
            final_image_url = entry.get("image_url")

        tool_chain_results.append(checkpoint_entry)
        if tool_payload is not None:
            tool_payload_results.append({"tool_name": tool_name, "payload": tool_payload})
        if raw_result is not None:
            tool_raw_results.append({"tool_name": tool_name, "raw": raw_result})

    checkpoint_metadata = {
        "tools_executed": tools_executed,
        "tool_chain_results": tool_chain_results,
        "tool_payload_results": tool_payload_results,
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


def _extract_list_items_from_raw(raw_result: Any) -> list[Any]:
    """Return list items from a raw MCP result when it clearly contains a list."""
    if isinstance(raw_result, list) and len(raw_result) > 1:
        return raw_result

    if isinstance(raw_result, dict):
        for key in ("results", "items", "data", "list", "records", "entries"):
            value = raw_result.get(key)
            if isinstance(value, list) and len(value) > 1:
                return value

    return []


def _find_repeated_tool_selected_value(
    tool_chain: list[str],
    tool_index: int,
    previous_results: list[Any],
) -> Any | None:
    """Auto-pick distinct items for explicit repeated tool entries in the chain."""
    if tool_index < 0 or tool_index >= len(tool_chain):
        return None

    current_tool = tool_chain[tool_index]
    block_start = tool_index
    while block_start > 0 and tool_chain[block_start - 1] == current_tool:
        block_start -= 1

    block_end = tool_index
    while block_end + 1 < len(tool_chain) and tool_chain[block_end + 1] == current_tool:
        block_end += 1

    block_len = block_end - block_start + 1
    if block_len <= 1:
        return None

    occurrence_index = tool_index - block_start
    for prev in reversed(previous_results):
        raw_result = getattr(prev, "raw_result", None)
        items = _extract_list_items_from_raw(raw_result)
        if len(items) >= block_len:
            return items[occurrence_index]

        metadata = getattr(prev, "metadata", None) or {}
        tool_raw_results = metadata.get("tool_raw_results") if isinstance(metadata, dict) else None
        if isinstance(tool_raw_results, list):
            for entry in reversed(tool_raw_results):
                raw = entry.get("raw") if isinstance(entry, dict) else None
                items = _extract_list_items_from_raw(raw)
                if len(items) >= block_len:
                    return items[occurrence_index]

    return None


def _hitl_response_decision(response: Any) -> str | None:
    """Extract the decision field from local and Temporal HITL responses."""
    if response is None:
        return None
    if isinstance(response, dict):
        return response.get("decision")
    return getattr(response, "decision", None)


# Natural-language patterns used to extract the success condition from descriptions
# that carry the "POLLING TOOL" marker but no explicit POLL_UNTIL: directive.
# Each pattern must capture (field, success_value) in groups 1 and 2.
_POLL_NL_PATTERNS: list[re.Pattern] = [
    # "STOP polling only when state is 'SUCCESS'"
    re.compile(
        r"STOP\s+polling\s+(?:only\s+)?when\s+['\"]?(\w[\w.]*)['\"]?\s+is\s+['\"](\w+)['\"]",
        re.IGNORECASE,
    ),
    # "Repeat until state is 'SUCCESS'" / "until state is 'SUCCESS'"
    re.compile(
        r"(?:Repeat\s+)?until\s+(?:the\s+(?:response\s+)?)?['\"]?(\w[\w.]*)['\"]?\s+is\s+['\"](\w+)['\"]",
        re.IGNORECASE,
    ),
    # "when state == 'SUCCESS'" / "when state equals 'SUCCESS'"
    re.compile(
        r"when\s+['\"]?(\w[\w.]*)['\"]?\s+(?:==|equals?)\s+['\"](\w+)['\"]",
        re.IGNORECASE,
    ),
    # "inspect the 'state' field … state is 'SUCCESS'"
    re.compile(
        r"inspect\s+the\s+['\"](\w[\w.]*)['\"].*?state\s+is\s+['\"](\w+)['\"]",
        re.IGNORECASE | re.DOTALL,
    ),
]


def _parse_poll_condition(description: str | None) -> dict | None:
    """Determine whether a tool is a polling tool and extract its exit condition.

    Detection order:
      1. Explicit ``POLL_UNTIL: <field> <op> <value>`` directive anywhere in
         the description (highest priority, most precise).
      2. ``POLLING TOOL`` marker anywhere in the description — the success
         condition is then extracted using natural-language regex patterns
         common in polling-tool descriptions (e.g. "STOP polling only when
         state is 'SUCCESS'", "until the response state is 'SUCCESS'").

    Explicit POLL_UNTIL format:
        POLL_UNTIL: <field.path> <operator> <value>
        POLL_UNTIL: <field.path> exists

    Supported operators (explicit format): ==, !=, >, >=, <, <=, in, exists

    Returns a dict with keys {field, operator, value} or None if the tool is
    not a polling tool.
    """
    if not description:
        return None

    # ── Priority 1: explicit POLL_UNTIL directive ────────────────────────
    explicit = re.search(r"POLL_UNTIL:\s*(.+?)(?:\n|$)", description, re.IGNORECASE)
    if explicit:
        parts = explicit.group(1).strip().split(None, 2)
        if len(parts) == 2 and parts[1].lower() == "exists":
            return {"field": parts[0], "operator": "exists", "value": None}
        if len(parts) == 3:
            field, operator, value = parts
            if operator in ("==", "!=", ">", ">=", "<", "<=", "in"):
                return {"field": field, "operator": operator, "value": value.strip("\"'")}

    # ── Priority 2: "POLLING TOOL" marker + NL condition extraction ──────
    if not re.search(r"\bPOLLING\s+TOOL\b", description, re.IGNORECASE):
        return None

    for pattern in _POLL_NL_PATTERNS:
        m = pattern.search(description)
        if m:
            logger.debug(
                "[POLL] Detected polling tool via NL pattern %r → field=%r value=%r",
                pattern.pattern[:60],
                m.group(1),
                m.group(2),
            )
            return {"field": m.group(1), "operator": "==", "value": m.group(2)}

    logger.warning(
        "[POLL] Description contains 'POLLING TOOL' but no extractable success "
        "condition was found. Add 'POLL_UNTIL: <field> == <value>' for reliable polling."
    )
    return None


def _navigate_field(obj: Any, path: str) -> Any:
    """Traverse *obj* using a dot-notation *path* with optional array indices.

    Supports:
        ``data.state``          → obj["data"]["state"]
        ``items[0].status``     → obj["items"][0]["status"]
    Returns None when any segment is missing or the type is incompatible.
    """
    current: Any = obj
    for part in path.split("."):
        if current is None:
            return None
        arr_match = re.match(r"^(\w+)\[(\d+)\]$", part)
        if arr_match:
            key, idx = arr_match.group(1), int(arr_match.group(2))
            current = current.get(key) if isinstance(current, dict) else None
            if isinstance(current, (list, tuple)) and idx < len(current):
                current = current[idx]
            else:
                return None
        elif isinstance(current, dict):
            current = current.get(part)
        else:
            return None
    return current


def _check_poll_condition(result: Any, condition: dict) -> bool:
    """Return True when *result* satisfies *condition* from _parse_poll_condition.

    Field path resolution strategy (tried in order):
      1. Navigate directly on *result* as-is.
      2. If the value is not found, probe common single-level wrapper keys
         (``workflow``, ``data``, ``result``, ``response``) so that the
         condition works regardless of how the executor envelopes the payload.
    This keeps the logic envelope-agnostic — it handles MCP executor responses,
    direct dict responses, and any future result shapes without code changes.
    """
    field = condition["field"]
    operator = condition["operator"]
    expected = condition["value"]

    # Resolve the field value: try raw result first, then common wrappers
    current = _navigate_field(result, field)
    if current is None and isinstance(result, dict):
        for wrapper_key in ("workflow", "data", "result", "response"):
            wrapped = result.get(wrapper_key)
            if isinstance(wrapped, dict):
                candidate = _navigate_field(wrapped, field)
                if candidate is not None:
                    current = candidate
                    break

    if operator == "exists":
        return current is not None
    if current is None:
        return False

    current_str = str(current).lower()
    expected_str = str(expected).lower() if expected is not None else ""

    if operator == "==":
        return current_str == expected_str
    if operator == "!=":
        return current_str != expected_str
    if operator == "in":
        candidates = {v.strip().lower() for v in expected_str.split(",")}
        return current_str in candidates

    # Numeric operators
    try:
        current_num = float(current)
        expected_num = float(expected_str)
    except (TypeError, ValueError):
        return False
    if operator == ">":
        return current_num > expected_num
    if operator == ">=":
        return current_num >= expected_num
    if operator == "<":
        return current_num < expected_num
    if operator == "<=":
        return current_num <= expected_num
    return False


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
        timeout_seconds: float = 300.0,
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
                    _injected_tool = injected.get("tool_name")
                    _current_tool = hitl_ctx.get("tool_name")
                    if _injected_tool == _current_tool:
                        # Same tool but a DIFFERENT scenario (e.g., injected=FILE_UPLOAD
                        # but current is MISSING_INPUT). Re-raise HITL_REQUIRED so the
                        # user is prompted for the current scenario — silently bypassing
                        # it would skip collecting required fields like SelectedCapabilityId.
                        # The injected response is preserved and will be consumed when its
                        # own scenario is reached later in this tool's execution.
                        logger.info(
                            f"[HITL-TEMPORAL] Same tool '{_current_tool}' but different "
                            f"scenario (injected={injected.get('scenario')!r}, "
                            f"current={hitl_ctx.get('scenario')!r}) "
                            f"— re-raising HITL for current scenario"
                        )
                        raise RuntimeError(
                            f"HITL_REQUIRED:{json.dumps(hitl_ctx, default=str)}"
                        )
                    # Different tool entirely: no injected response for this tool.
                    # Proceed with whatever args are available — tools must not be
                    # skipped unless the user explicitly requests it.
                    logger.info(
                        f"[HITL-TEMPORAL] No injected response for tool '{_current_tool}' "
                        f"(index={hitl_ctx.get('tool_index')}, injected targets "
                        f"'{_injected_tool}' index={injected.get('tool_index')}) "
                        f"— proceeding with available args"
                    )
                    return None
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
            mcp_extra_metadata: dict = {}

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

            # ── Tier 2: Agent execution via direct API ────
            elif agent.runtime and agent.runtime.get("http_config"):
                http_config = agent.runtime["http_config"]
                api_endpoint = http_config.get("base_url")
                http_method = http_config.get("http_method") or http_config.get(
                    "method"
                )

                if api_endpoint and http_method:
                    logger.info(
                        f"[Tier-2 AGENT] Executing step {step.step_id} via agent API: "
                        f"{agent.agent_id} -> {api_endpoint}"
                    )
                    output = await self._call_agent_api_directly(context)
                    model_used = f"direct-api:{api_endpoint}"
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
            }
            result_metadata.update(mcp_extra_metadata)

            return StepResult(
                step_id=step.step_id,
                status=ExecutionStatus.SUCCESS,
                output=output,
                error=None,
                duration_ms=duration_ms,
                agent_used=agent.agent_id,
                metadata=result_metadata,
                started_at=started_at,
                completed_at=datetime.utcnow(),
            )

        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            error_msg = str(e)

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
            prompt_parts.extend(
                [
                    "Previous Steps Completed:",
                ]
            )
            for prev_result in context.previous_results:
                if prev_result.status == ExecutionStatus.SUCCESS:
                    prompt_parts.append(f"- {prev_result.step_id}: ✓ Completed")
            prompt_parts.append("")

        prompt_parts.extend(
            [
                "Deliver your response as the step output. Be comprehensive and actionable.",
            ]
        )

        return "\n".join(prompt_parts)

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

    def _prepare_request_body(self, agent, step, content_type: str):
        """
        Prepare request body dynamically based on Content-Type header.

        Args:
            agent: ResolvedAgent with configuration
            step: NormalizedStep with step details
            content_type: Content-Type header value from config

        Returns:
            Tuple of (data, files) for requests library
            - For JSON: returns (payload_dict, None)
            - For multipart/form-data: returns (form_data_dict, files_dict)
            - For application/x-www-form-urlencoded: returns (form_data_dict, None)
        """
        # Base payload data
        base_data = {"query": step.description}

        # Normalize content type (remove charset and other parameters)
        content_type_normalized = content_type.lower().split(";")[0].strip()

        logger.info(
            f"Preparing request body for Content-Type: {content_type_normalized}"
        )

        if content_type_normalized == "application/json":
            # JSON payload - return as dict for json parameter
            return base_data, None

        if content_type_normalized == "multipart/form-data":
            # Multipart form data - prepare form fields and files
            # For multipart, we send data as form fields
            form_data = {"query": step.description}

            # Files dict for multipart (empty for now, can be extended)
            files = {}

            # Check if there are any file attachments in the config or step metadata
            if agent.config.get("file_fields"):
                # If config specifies file fields, prepare them
                file_fields = agent.config.get("file_fields", {})
                for field_name, file_info in file_fields.items():
                    # This can be extended to handle actual file uploads
                    files[field_name] = (
                        file_info.get("filename", "file.txt"),
                        file_info.get("content", ""),
                        file_info.get("content_type", "text/plain"),
                    )

            return form_data, files

        if content_type_normalized == "application/x-www-form-urlencoded":
            # URL-encoded form data
            form_data = {"query": step.description}
            return form_data, None

        # Default to JSON for unknown content types
        logger.warning(
            f"Unknown Content-Type: {content_type_normalized}, defaulting to JSON"
        )
        return base_data, None

    async def _call_agent_api_directly(self, context: StepContext) -> str:
        """
        Call agent via direct HTTP API instead of LiteLLM proxy.
        Uses runtime.http_config for endpoint and configuration.

        Args:
            context: Step execution context

        Returns:
            HTML content output from agent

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
        headers = http_config.get("headers", {})
        timeout = http_config.get("timeout", 300)

        # Build full URL
        api_url = f"{base_url}{execute_path}"

        logger.info(f"Direct API call to {api_url}")
        logger.info(f"HTTP Method: {http_method}")

        # Build request payload
        payload = {"query": step.description}

        # Get Content-Type from headers (default to application/json)
        content_type = headers.get("Content-Type", "application/json")

        # Prepare request body based on Content-Type
        payload_data, files = self._prepare_request_body(agent, step, content_type)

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
            multipart_fields = {k: (None, str(v)) for k, v in payload_data.items()}
            if files:
                multipart_fields.update(files)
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

        # Execute single HTTP POST request
        response = await loop.run_in_executor(
            None, lambda: requests.post(**request_kwargs)
        )

        # Check response status
        if response.status_code == 422:
            error_detail = response.json().get("detail", "Validation error")
            logger.error(f"Agent API validation error: {error_detail}")
            raise Exception(f"Agent API validation error: {error_detail}")

        response.raise_for_status()

        # Parse response
        result = response.json()

        if not result.get("success"):
            error_msg = result.get("error", "Unknown error")
            logger.error(f"Agent API returned error: {error_msg}")
            raise Exception(f"Agent API error: {error_msg}")

        # Extract both HTML and Markdown content
        html_content = result.get("html_content", "")
        md_content = result.get("md_content", "")

        logger.info(f"Agent API success for step: {step.step_id}")
        logger.info(
            f"Response contains - HTML: {len(html_content)} chars, MD: {len(md_content)} chars"
        )

        # Return as JSON string if both formats are present, otherwise return HTML only
        if html_content and md_content:
            output = json.dumps(
                {"html_content": html_content, "md_content": md_content}
            )
            logger.info(
                f"Returning combined output with both formats ({len(output)} chars)"
            )
            return output
        if html_content:
            logger.info(f"Returning HTML content only ({len(html_content)} chars)")
            return html_content
        if md_content:
            logger.info(f"Returning MD content only ({len(md_content)} chars)")
            return md_content
        logger.warning("No content returned from agent API")
        return ""

    # ------------------------------------------------------------------
    # TODO - Market Research UMP - Demo (Not product due to scripted flow)
    # MCP Tool Execution Methods
    # ------------------------------------------------------------------

    async def _emit_tool_chain_result(
        self,
        context: StepContext,
        tool_result_entry: dict[str, Any],
        extra_metadata: dict[str, Any],
    ) -> None:
        """Persist and emit a per-tool result entry for streaming and Temporal resume."""
        extra_metadata["tool_chain_results"].append(tool_result_entry)

        total_tools = int(tool_result_entry.get("total_tools", 1) or 1)
        tool_name = tool_result_entry.get("tool_name", "tool")
        tool_index = int(tool_result_entry.get("tool_index", 0) or 0)
        tool_status = tool_result_entry.get("tool_status", "success")
        message = f"Tool {tool_index + 1}/{total_tools}: {tool_name}"
        if tool_status == "skipped":
            message = f"Tool {tool_index + 1}/{total_tools} skipped: {tool_name}"

        _on_step_event = context.metadata.get("on_step_event")
        if _on_step_event and total_tools > 1:
            _tool_event = StepEvent(
                type=StepEventType.TOOL_RESULT,
                step=context.step,
                message=message,
                hitl_context=tool_result_entry,
            )
            await _on_step_event(_tool_event)

        _signal_tool_result = context.metadata.get("_signal_tool_result")
        if _signal_tool_result and total_tools > 1:
            try:
                signal_payloads = _build_tool_result_signal_payloads(tool_result_entry)
                if len(signal_payloads) > 1:
                    logger.info(
                        f"[MCP-EXEC] Chunking tool result signal payload for "
                        f"'{tool_name}' step {context.step.step_id} "
                        f"into {len(signal_payloads)} packets"
                    )
                elif signal_payloads[0].get("signal_payload_compacted"):
                    logger.info(
                        f"[MCP-EXEC] Compacted tool result signal payload for "
                        f"'{tool_name}' step {context.step.step_id} "
                        f"to {_estimate_json_size_bytes(signal_payloads[0])} bytes"
                    )
                for signal_payload in signal_payloads:
                    await _signal_tool_result(signal_payload)
            except Exception as _sig_err:
                logger.warning(
                    f"[MCP-EXEC] Tool result signal failed (non-fatal): {_sig_err}"
                )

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
            "tool_payload_results": [],  # prior request payloads for next-tool generation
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
        )

        class _SyntheticPrev:
            """Carries a previous in-chain tool result for context propagation.

            Holds both the markdown-rendered output (for human-readable context)
            and the raw result dict from the tool (for structured ID/value extraction).
            """
            def __init__(
                self,
                output: str,
                raw_result: dict | None = None,
                tool_name: str | None = None,
                tool_payload: dict | None = None,
            ):
                self.output = output
                # raw_result is the unmodified dict returned by executor.call()
                # Used by _llm_build_tool_arguments to extract exact IDs/values.
                self.raw_result: dict | None = raw_result
                self.tool_name = tool_name
                self.tool_payload: dict | None = tool_payload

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
            repeated_selected_value = _find_repeated_tool_selected_value(
                tool_chain,
                idx,
                chain_context,
            )
            if repeated_selected_value is not None:
                selected_value = repeated_selected_value
                logger.info(
                    f"[MCP-EXEC] Auto-selected repeated invocation item "
                    f"{idx + 1}/{len(tool_chain)} for tool '{current_tool}'"
                )
            if _prev_raw_result is not None:
                if selected_value is None:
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
            llm_should_skip = False
            llm_skip_reason: str | None = None

            if current_tool not in _HEURISTIC_ONLY_TOOLS and tool_schema is not None:
                payload_result = await self._llm_analyze_tool_payload(
                    tool_name=current_tool,
                    tool_description=tool_description,
                    tool_schema=tool_schema,
                    step=step,
                    previous_results=chain_context,
                    selected_value=selected_value,
                )
                preliminary_args = payload_result["arguments"]
                llm_missing_fields = payload_result.get("missing_fields", [])
                llm_should_skip = bool(payload_result.get("should_skip", False))
                llm_skip_reason = payload_result.get("skip_reason")
            else:
                # Heuristic-only tools or no schema — use existing builder
                preliminary_args = await self._build_tool_arguments(
                    tool_name=current_tool,
                    tool_description=tool_description,
                    tool_schema=tool_schema,
                    step=step,
                    previous_results=chain_context,
                )

            # ── Post-heuristic gap detection ─────────────────────────────────
            # Catch ALL missing inputs in one pass:
            #  1. Top-level required params missing, empty, or placeholder strings
            #  2. Top-level file params not yet provided
            #  3. Fields the tool description explicitly marks HITL-mandatory
            #     (including fields nested inside a JSON-string param like "payload")
            # This runs for BOTH LLM-analyze and heuristic paths so everything
            # gets collected into a single MISSING_INPUT HITL card.
            _file_params_collected_via_missing_input: set[str] = set()
            if tool_schema:
                _placeholder_re = re.compile(
                    r"<\s*(user|client|human|provide|enter|given|required|input)[^>]*>",
                    re.IGNORECASE,
                )
                _properties = tool_schema.get("properties", {})
                _required_set = set(tool_schema.get("required", []))
                _file_param_names = set(_schema_has_file_params(tool_schema))
                _already_flagged = {
                    m["name"] for m in llm_missing_fields if isinstance(m, dict)
                }

                # All fields the description explicitly marks as user-mandatory
                _mandate_fields = set(_extract_hitl_required_fields(tool_description or ""))
                if _mandate_fields:
                    logger.info(
                        f"[MCP-EXEC] HITL-mandate fields for '{current_tool}': "
                        f"{_mandate_fields}"
                    )

                # ── Top-level required field checks ──
                for _pn in _required_set:
                    if _pn in _already_flagged:
                        continue
                    _prop = _properties.get(_pn, {})
                    _val = preliminary_args.get(_pn)

                    _is_missing = _val is None or _val == ""
                    _is_placeholder = isinstance(_val, str) and bool(
                        _placeholder_re.search(_val)
                    )
                    _is_unresolved_file = _pn in _file_param_names and not (
                        isinstance(_val, str) and len(_val) > 100
                    )
                    _is_mandate = _pn in _mandate_fields

                    if _is_missing or _is_placeholder or _is_unresolved_file or _is_mandate:
                        _removed = None
                        if _is_placeholder or (_is_mandate and not _is_missing):
                            _removed = preliminary_args.pop(_pn, None)
                        _sugg: list[dict] = []
                        if (
                            _is_mandate and _removed is not None
                            and isinstance(_removed, str) and _removed.strip()
                            and not _is_placeholder
                        ):
                            _sugg = [{
                                "label": str(_removed),
                                "value": _removed,
                                "reason": "Auto-detected — confirm or change",
                            }]
                        _ftype = _prop.get("type", "string")
                        if _pn in _file_param_names and "(file upload)" not in _ftype:
                            _ftype += " (file upload)"
                        if _pn in _file_param_names:
                            _file_params_collected_via_missing_input.add(_pn)
                        llm_missing_fields.append({
                            "name": _pn,
                            "type": _ftype,
                            "description": _prop.get("description", ""),
                            "reason": (
                                f"Tool description requires user to provide '{_pn}' (HITL mandatory)"
                                if _is_mandate and not _is_missing and not _is_unresolved_file
                                else "File upload required by user"
                                if _pn in _file_param_names
                                else "Value is a placeholder — actual input required"
                                if _is_placeholder
                                else "Required value not available in context"
                            ),
                            "suggestions": _sugg,
                            "allow_free_text": not bool(_prop.get("enum")),
                            **({"enum": _prop["enum"]} if _prop.get("enum") else {}),
                        })
                        _already_flagged.add(_pn)

                # ── Nested HITL-mandate fields inside JSON-string params ──
                # e.g. SelectedCapabilityId inside payload='{...}'
                _nested_mandate = _mandate_fields - _required_set - _already_flagged
                _containers_with_nested: set[str] = set()
                if _nested_mandate:
                    for _arg_name, _arg_val in list(preliminary_args.items()):
                        if not isinstance(_arg_val, str) or not _arg_val.lstrip().startswith("{"):
                            continue
                        try:
                            _parsed_json = json.loads(_arg_val)
                        except (json.JSONDecodeError, ValueError):
                            continue
                        if not isinstance(_parsed_json, dict):
                            continue
                        for _nc in list(_nested_mandate):
                            if _nc not in _parsed_json:
                                continue
                            _auto = _parsed_json[_nc]
                            _nsugg: list[dict] = []
                            if _auto and str(_auto).strip():
                                _nsugg = [{
                                    "label": str(_auto),
                                    "value": _auto,
                                    "reason": "Auto-detected — confirm or change",
                                }]
                            llm_missing_fields.append({
                                "name": _nc,
                                "type": "string",
                                "description": f"User-mandatory field inside '{_arg_name}'",
                                "reason": f"Tool description requires user to provide '{_nc}' (HITL mandatory)",
                                "suggestions": _nsugg,
                                "allow_free_text": True,
                                "_nested_in": _arg_name,
                            })
                            _already_flagged.add(_nc)
                            _nested_mandate.discard(_nc)
                            _containers_with_nested.add(_arg_name)
                            logger.info(
                                f"[MCP-EXEC] Nested HITL-mandate field '{_nc}' "
                                f"extracted from '{_arg_name}' for '{current_tool}'"
                            )

                # ── Remove redundant JSON-container params ──────────────
                # If a HITL field's current value in preliminary_args is a
                # JSON string whose keys overlap with OTHER fields already in
                # the HITL list, the container is redundant — we're already
                # asking for the specific sub-fields the user needs to fill.
                # This covers both LLM-flagged and gap-detection-flagged fields.
                _all_hitl_names = {
                    m["name"] for m in llm_missing_fields if isinstance(m, dict)
                }
                _containers_to_remove: set[str] = set()
                _nested_in_map: dict[str, str] = {}
                for _mf in list(llm_missing_fields):
                    if not isinstance(_mf, dict):
                        continue
                    _mf_name = _mf.get("name", "")
                    _mf_val = preliminary_args.get(_mf_name)
                    if not isinstance(_mf_val, str) or not _mf_val.lstrip().startswith("{"):
                        continue
                    try:
                        _parsed = json.loads(_mf_val)
                    except (json.JSONDecodeError, ValueError):
                        continue
                    if not isinstance(_parsed, dict):
                        continue
                    # Any sub-key of this JSON that is also a HITL field?
                    _overlap = (_all_hitl_names - {_mf_name}) & set(_parsed.keys())
                    if _overlap:
                        _containers_to_remove.add(_mf_name)
                        for _sub in _overlap:
                            _nested_in_map[_sub] = _mf_name

                if _containers_to_remove:
                    # Tag sub-fields with _nested_in so HITL response handler
                    # knows to inject user values back into the JSON container
                    for _mf in llm_missing_fields:
                        if (
                            isinstance(_mf, dict)
                            and _mf.get("name") in _nested_in_map
                            and "_nested_in" not in _mf
                        ):
                            _mf["_nested_in"] = _nested_in_map[_mf["name"]]
                    # Drop the containers themselves
                    llm_missing_fields = [
                        _mf for _mf in llm_missing_fields
                        if not (
                            isinstance(_mf, dict)
                            and _mf.get("name") in _containers_to_remove
                        )
                    ]
                    for _cn in _containers_to_remove:
                        logger.info(
                            f"[MCP-EXEC] Removed container param '{_cn}' from HITL fields "
                            f"— asking for specific nested fields instead for '{current_tool}'"
                        )

                if llm_missing_fields:
                    logger.info(
                        f"[MCP-EXEC] Total HITL fields for '{current_tool}': "
                        f"{[m['name'] for m in llm_missing_fields if isinstance(m, dict)]}"
                    )

            # Auto-skip when LLM determined the tool's preconditions are not met
            if llm_should_skip:
                logger.info(
                    f"[MCP-EXEC] Auto-skipping '{current_tool}': "
                    f"{llm_skip_reason or 'preconditions not met'}"
                )
                await self._emit_tool_chain_result(
                    context,
                    {
                        "step_id": context.step.step_id,
                        "tool_name": current_tool,
                        "tool_index": idx,
                        "total_tools": len(tool_chain),
                        "tool_output": "",
                        "tool_status": "skipped",
                        "skip_reason": llm_skip_reason
                        or "Tool preconditions not met — skipped automatically.",
                    },
                    extra_metadata,
                )
                continue

            # Inject list-selection value into args if applicable
            if selected_value is not None and not isinstance(selected_value, (dict, list)):
                required_params = tool_schema.get("required", []) if tool_schema else []
                for rp in required_params:
                    if rp not in preliminary_args:
                        preliminary_args[rp] = selected_value
                        logger.info(
                            f"[HITL] LIST_SELECTION: injected selected value "
                            f"into param '{rp}' for tool '{current_tool}'"
                        )
                        break

            # ── HITL Step 3: Pause for ALL fields in a single card ───────────
            # Collect missing top-level params, file params, and HITL-mandatory
            # nested fields into one MISSING_INPUT pause.
            if llm_missing_fields:
                # Tag file-type params for frontend rendering
                if tool_schema:
                    for _mf in llm_missing_fields:
                        if isinstance(_mf, dict) and _mf.get("name") in _file_param_names:
                            if "(file upload)" not in (_mf.get("type") or ""):
                                _mf["type"] = _mf.get("type", "string") + " (file upload)"
                            _file_params_collected_via_missing_input.add(_mf["name"])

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
                        # Inject nested HITL values back into their JSON-string container
                        _nested_fields = [
                            _mf for _mf in llm_missing_fields
                            if isinstance(_mf, dict) and _mf.get("_nested_in")
                        ]
                        for _nf in _nested_fields:
                            _container = _nf["_nested_in"]
                            _fname = _nf["name"]
                            _uval = provided.pop(_fname, None)
                            if _uval is None:
                                continue
                            _cval = preliminary_args.get(_container, "")
                            if isinstance(_cval, str) and _cval.lstrip().startswith("{"):
                                try:
                                    _cj = json.loads(_cval)
                                    _cj[_fname] = _uval
                                    preliminary_args[_container] = json.dumps(_cj)
                                    logger.info(
                                        f"[HITL] Injected '{_fname}'='{_uval}' "
                                        f"into '{_container}' for '{current_tool}'"
                                    )
                                except (json.JSONDecodeError, ValueError):
                                    provided[_fname] = _uval  # fallback to top-level
                        # Map remaining values to schema fields
                        if provided:
                            preliminary_args = await self._llm_map_hitl_values(
                                tool_name=current_tool,
                                tool_description=tool_description,
                                tool_schema=tool_schema,
                                user_provided=provided,
                                missing_fields=llm_missing_fields,
                                existing_args=preliminary_args,
                            )
                        logger.info(
                            f"[HITL] MISSING_INPUT: user values mapped for '{current_tool}'"
                        )

            # Suppress separate FILE_UPLOAD HITL when file already collected above
            if _file_params_collected_via_missing_input and not presigned_data:
                presigned_data = {"content": True}  # sentinel — skip check_file_upload
                context.metadata["presigned_data"] = presigned_data
                logger.info(
                    f"[MCP-EXEC] File params {_file_params_collected_via_missing_input} "
                    f"collected via MISSING_INPUT — suppressing FILE_UPLOAD HITL"
                )

            # ── Fetch presigned URLs found in file params and convert to base64 ──
            if tool_schema:
                for _fp in _schema_has_file_params(tool_schema):
                    _url_val = preliminary_args.get(_fp, "")
                    if isinstance(_url_val, str) and _url_val.startswith(("http://", "https://")):
                        logger.info(
                            f"[MCP-EXEC] File param '{_fp}' contains a presigned URL, "
                            f"fetching FULL URL: {_url_val}"
                        )
                        _fetcher = PresignedURLFetcher(timeout=60)
                        _fetch_result = await _fetcher.fetch(_url_val)
                        if _fetch_result:
                            _bytes, _ctype, _fname = _fetch_result
                            logger.info(
                                f"[MCP-EXEC] Presigned URL fetch SUCCESS for '{_fp}': "
                                f"{len(_bytes)} bytes, content_type={_ctype}, filename={_fname}"
                            )
                            logger.info(
                                f"[MCP-EXEC] Raw bytes preview (first 200): {repr(_bytes[:200])}"
                            )
                            b64_content = base64.b64encode(_bytes).decode("utf-8")
                            logger.info(
                                f"[MCP-EXEC] Base64 encoded: {len(b64_content)} chars, "
                                f"preview (first 200): {b64_content[:200]}..."
                            )
                            preliminary_args[_fp] = b64_content
                            presigned_data = {
                                "content": _bytes,
                                "content_type": _ctype,
                                "filename": _fname,
                            }
                            context.metadata["presigned_data"] = presigned_data
                            logger.info(
                                f"[MCP-EXEC] INJECTED base64 into '{_fp}' for tool '{current_tool}' "
                                f"({len(_bytes)} bytes -> {len(b64_content)} chars base64). "
                                f"Tool will now execute with file data."
                            )
                        else:
                            logger.error(
                                f"[MCP-EXEC] FAILED to fetch presigned URL for '{_fp}'. "
                                f"URL: {_url_val}. "
                                f"The tool will NOT have file data and may fail."
                            )
                        break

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

            # Inject Base64-encoded presigned file content into file parameters
            if presigned_data and presigned_data.get("content") and tool_schema:
                file_params = _schema_has_file_params(tool_schema)
                if file_params:
                    b64_content = base64.b64encode(presigned_data["content"]).decode("utf-8")
                    for fp in file_params:
                        if fp not in preliminary_args:
                            preliminary_args[fp] = b64_content
                            logger.info(
                                f"[MCP-EXEC] Injected Base64 presigned file content into "
                                f"param '{fp}' for tool '{current_tool}' "
                                f"({len(presigned_data['content'])} bytes → base64)"
                            )
                            break

            # Use preliminary_args (possibly enriched by HITL) as final arguments
            arguments = preliminary_args
            serialized_tool_payload = None
            history_tool_payload = None
            try:
                serialized_tool_payload = json.loads(
                    json.dumps(arguments, default=str, ensure_ascii=False)
                )
                history_tool_payload = _sanitize_tool_payload_for_history(
                    serialized_tool_payload,
                    tool_schema,
                )
            except Exception:
                serialized_tool_payload = None
                history_tool_payload = None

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
            # Polling: re-execute tool until description condition met (≤600 s)
            _poll_condition = _parse_poll_condition(tool_description)
            _poll_timeout = 600.0
            _poll_interval = 30.0
            _poll_start: float | None = None
            while True:
                try:
                    result = await executor.call(current_tool, arguments)
                    _prev_raw_result = result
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
                    # ── Result polling ───────────────────────────────────────
                    if _poll_condition is not None:
                        if _poll_start is None:
                            _poll_start = asyncio.get_event_loop().time()
                        _elapsed = asyncio.get_event_loop().time() - _poll_start
                        if _check_poll_condition(result, _poll_condition):
                            logger.info(
                                f"[POLL] Tool '{current_tool}' condition met "
                                f"after {_elapsed:.1f}s"
                            )
                        elif _elapsed + _poll_interval < _poll_timeout:
                            logger.info(
                                f"[POLL] Tool '{current_tool}' condition not met "
                                f"({_elapsed:.1f}s elapsed) — retrying in "
                                f"{_poll_interval}s"
                            )
                            await asyncio.sleep(_poll_interval)
                            continue
                        else:
                            logger.warning(
                                f"[POLL] Tool '{current_tool}' timed out after "
                                f"{_elapsed:.1f}s — proceeding with last result"
                            )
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

            if current_md.strip() or _prev_raw_result is not None or history_tool_payload is not None:
                if current_md.strip():
                    md_sections.append(current_md)
                chain_context.append(
                    _SyntheticPrev(
                        current_md,
                        raw_result=result if _prev_raw_result is not None else None,
                        tool_name=current_tool,
                        tool_payload=history_tool_payload,
                    )
                )

                extra_metadata["tools_executed"].append(current_tool)
                if history_tool_payload is not None:
                    extra_metadata["tool_payload_results"].append(
                        {
                            "tool_name": current_tool,
                            "payload": history_tool_payload,
                        }
                    )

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
                if history_tool_payload is not None:
                    _tool_result_entry["tool_payload"] = history_tool_payload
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
                await self._emit_tool_chain_result(context, _tool_result_entry, extra_metadata)

            if current_image_url:
                final_image_url = current_image_url

        md_content = "\n\n".join(md_sections).strip()

        if final_image_url:
            extra_metadata["image_url"] = final_image_url

        # Return raw MCP output payloads (single-tool returns raw payload directly).
        if extra_metadata.get("tool_raw_results"):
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
        # Include all previous steps with smart trimming to preserve
        # important data (IDs, keys, conclusions) while staying within budget.
        if context.previous_results:
            parts.append("## Context from earlier steps\n")
            _ctx_chars_used = 0
            for prev in context.previous_results:
                if _ctx_chars_used >= _MD_CONTEXT_TOTAL_BUDGET_CHARS:
                    break
                if prev.status != ExecutionStatus.SUCCESS or not prev.output:
                    continue
                md = self._extract_md_from_output(prev.output)
                if md:
                    remaining = _MD_CONTEXT_TOTAL_BUDGET_CHARS - _ctx_chars_used
                    per_step = min(_MD_CONTEXT_PER_STEP_CHARS, remaining)
                    trimmed = _smart_trim(md, per_step)
                    parts.append(f"### {prev.step_id}\n{trimmed}\n---\n")
                    _ctx_chars_used += len(trimmed)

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
    def _find_json_string_field_issues(
        tool_name: str,
        arguments: dict,
        tool_schema: dict,
    ) -> list[dict]:
        """Detect problems in string fields that contain JSON-encoded values.

        A field is considered a JSON-string field when its schema type is
        ``"string"`` and its description mentions ``"json"`` (case-insensitive),
        OR when the generated value clearly begins with ``{`` or ``[``.

        For each such field the following checks run:
        1. Value is not parseable as JSON  → flag for HITL.
        2. Value parses to an empty dict/list  → flag for HITL.
        3. Inner keys referenced in the field description that are either absent
           from the parsed object OR present with an empty-string / null value
        4. Generic scan: any inner key whose value is an empty string ("")
           → flag for HITL regardless of whether the key appears in the
           description (catches fileData[0].fileName="" etc.).

        Returns a list of missing-field dicts (same shape as valid_missing) for
        every issue found.  Only fields actually present in *arguments* are
        checked; top-level absent required fields are handled by the caller's
        safety-net loop.
        """
        properties = tool_schema.get("properties", {})
        issues: list[dict] = []
        already_flagged: set[str] = set()

        for field_name, value in arguments.items():
            if not isinstance(value, str) or not value:
                continue

            prop = properties.get(field_name, {})
            description = prop.get("description", "")
            is_json_field = (
                prop.get("type") == "string"
                and "json" in description.lower()
            ) or value.lstrip().startswith(("{", "["))

            if not is_json_field:
                continue

            # ── Check 1: value must be valid JSON ────────────────────────────
            try:
                parsed = json.loads(value)
            except (json.JSONDecodeError, ValueError):
                if field_name not in already_flagged:
                    issues.append({
                        "name": field_name,
                        "type": "string",
                        "description": description,
                        "reason": (
                            f"Field '{field_name}' expects a valid JSON string "
                            "but the generated value is not parseable JSON."
                        ),
                        "suggestions": [],
                        "allow_free_text": True,
                    })
                    already_flagged.add(field_name)
                    logger.warning(
                        f"[MCP-EXEC] JSON string field '{field_name}' for "
                        f"'{tool_name}' has unparseable value — flagging for HITL"
                    )
                continue

            # ── Check 2: parsed value must not be empty ──────────────────────
            if parsed == {} or parsed == []:
                if field_name not in already_flagged:
                    issues.append({
                        "name": field_name,
                        "type": "string",
                        "description": description,
                        "reason": (
                            f"Field '{field_name}' expects a non-empty JSON string "
                            "but the generated value is an empty object or array."
                        ),
                        "suggestions": [],
                        "allow_free_text": True,
                    })
                    already_flagged.add(field_name)
                    logger.warning(
                        f"[MCP-EXEC] JSON string field '{field_name}' for "
                        f"'{tool_name}' is empty — flagging for HITL"
                    )
                continue

            if not isinstance(parsed, dict):
                # Array with items or a scalar — no inner-key check possible.
                continue

            # ── Check 3: inner keys from description that are absent OR blank ─
            # Extract quoted identifiers from the description (e.g. "variantId").
            # Flag a key when it is either absent from the parsed dict entirely,
            # or present but holding an empty string ("") or null value — both
            # indicate the LLM could not resolve the real value.
            expected_inner: list[str] = re.findall(
                r'"([a-zA-Z_][a-zA-Z0-9_]*)"', description
            )
            seen_desc: set[str] = set()
            unique_expected: list[str] = []
            for k in expected_inner:
                if k not in seen_desc:
                    seen_desc.add(k)
                    unique_expected.append(k)

            problem_from_desc: list[str] = []
            for k in unique_expected:
                if k not in parsed:
                    problem_from_desc.append(k)
                elif parsed[k] == "" or parsed[k] is None:
                    problem_from_desc.append(k)

            if problem_from_desc and field_name not in already_flagged:
                issues.append({
                    "name": field_name,
                    "type": "string",
                    "description": description,
                    "reason": (
                        f"JSON string for '{field_name}' has missing or empty "
                        f"inner field(s): {problem_from_desc}. "
                        "Please provide a complete JSON string with all required values."
                    ),
                    "suggestions": [],
                    "allow_free_text": True,
                })
                already_flagged.add(field_name)
                logger.warning(
                    f"[MCP-EXEC] JSON string field '{field_name}' for "
                    f"'{tool_name}' has missing/empty inner keys {problem_from_desc} "
                    "(from description) — flagging for HITL"
                )

            # ── Check 4: generic scan — any inner key with an empty string ───
            # Catches fields not mentioned in the description (e.g.
            # fileData[0].fileName="") that the LLM left blank because it had
            # no value to put there.  Null values are excluded here because
            # some fields are legitimately nullable (e.g. ToBeDigitalTwinUid).
            if field_name not in already_flagged:
                blank_inner: list[str] = [
                    k for k, v in parsed.items()
                    if isinstance(v, str) and v == ""
                ]
                if blank_inner:
                    issues.append({
                        "name": field_name,
                        "type": "string",
                        "description": description,
                        "reason": (
                            f"JSON string for '{field_name}' contains inner "
                            f"field(s) with empty values: {blank_inner}. "
                            "Please provide a complete JSON string with all required values."
                        ),
                        "suggestions": [],
                        "allow_free_text": True,
                    })
                    already_flagged.add(field_name)
                    logger.warning(
                        f"[MCP-EXEC] JSON string field '{field_name}' for "
                        f"'{tool_name}' has blank inner keys {blank_inner} — "
                        "flagging for HITL"
                    )

        return issues

    @staticmethod
    def _split_relevance_terms(value: str | None) -> set[str]:
        """Split names and descriptions into lower-case relevance terms."""
        if not value:
            return set()

        expanded = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", value)
        expanded = expanded.replace("_", " ").replace("-", " ")
        stop_words = {
            "a",
            "an",
            "and",
            "any",
            "are",
            "array",
            "as",
            "be",
            "by",
            "field",
            "for",
            "from",
            "in",
            "into",
            "is",
            "it",
            "json",
            "of",
            "on",
            "or",
            "required",
            "schema",
            "string",
            "the",
            "this",
            "to",
            "tool",
            "type",
            "use",
            "value",
            "with",
        }

        terms: set[str] = set()
        for token in re.findall(r"[A-Za-z0-9]+", expanded.lower()):
            if len(token) < 2 or token in stop_words:
                continue
            terms.add(token)
        return terms

    @classmethod
    def _build_tool_relevance_terms(
        cls,
        tool_name: str | None,
        tool_schema: dict | None,
        tool_description: str | None,
    ) -> set[str]:
        """Collect keywords that identify useful fragments for the next tool."""
        terms = {
            "code",
            "id",
            "ids",
            "key",
            "keys",
            "name",
            "names",
            "slug",
            "status",
            "title",
            "type",
            "url",
            "value",
        }
        terms.update(cls._split_relevance_terms(tool_name))
        terms.update(cls._split_relevance_terms(tool_description))

        if isinstance(tool_schema, dict):
            properties = tool_schema.get("properties", {}) or {}
            for field_name, prop in properties.items():
                terms.update(cls._split_relevance_terms(field_name))
                if isinstance(prop, dict):
                    terms.update(cls._split_relevance_terms(prop.get("description")))
                    if prop.get("enum"):
                        for option in prop["enum"]:
                            if isinstance(option, str):
                                terms.update(cls._split_relevance_terms(option))
            for required_name in tool_schema.get("required", []) or []:
                if isinstance(required_name, str):
                    terms.update(cls._split_relevance_terms(required_name))

        return terms

    @classmethod
    def _text_matches_relevance(cls, text: str, relevance_terms: set[str]) -> bool:
        """Return whether text is likely relevant to the next tool payload."""
        if not text:
            return False
        lowered = text.lower()
        compact = re.sub(r"[^a-z0-9]", "", lowered)
        for term in relevance_terms:
            if term in lowered:
                return True
            compact_term = re.sub(r"[^a-z0-9]", "", term)
            if compact_term and compact_term in compact:
                return True
        return False

    @classmethod
    def _path_matches_relevance(cls, path: str, key: str, relevance_terms: set[str]) -> bool:
        """Return whether a JSON path or key is relevant to the next tool."""
        return cls._text_matches_relevance(path, relevance_terms) or cls._text_matches_relevance(
            key, relevance_terms
        )

    @staticmethod
    def _clip_text(text: str, limit: int) -> str:
        """Clip text to a fixed character budget while preserving head and tail."""
        if limit <= 0:
            return ""
        if len(text) <= limit:
            return text
        if limit <= 40:
            return text[:limit]
        head = max(20, int(limit * 0.7))
        tail = max(10, limit - head - 17)
        return f"{text[:head]}\n... [truncated] ...\n{text[-tail:]}"

    @classmethod
    def _trim_text_to_relevant_excerpt(
        cls,
        text: str,
        relevance_terms: set[str],
        max_chars: int,
    ) -> str:
        """Reduce large plain-text outputs to the most relevant lines."""
        if len(text) <= max_chars:
            return text

        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if not lines:
            return cls._clip_text(text, max_chars)

        selected: list[str] = []
        seen: set[str] = set()

        def add_lines(candidates: list[str]) -> None:
            for line in candidates:
                if line in seen:
                    continue
                projected = "\n".join(selected + [line])
                if len(projected) > max_chars:
                    break
                selected.append(line)
                seen.add(line)

        relevant_lines = [line for line in lines if cls._text_matches_relevance(line, relevance_terms)]
        identifier_lines = [
            line
            for line in lines
            if re.search(r"\b(id|name|code|slug|title|status|url|uri)\b", line, re.IGNORECASE)
        ]

        add_lines(relevant_lines)
        add_lines(identifier_lines)
        add_lines(lines[:5])
        add_lines(lines[-5:])

        excerpt = "\n".join(selected).strip()
        if not excerpt:
            excerpt = text
        return cls._clip_text(excerpt, max_chars)

    @classmethod
    def _extract_relevant_json_fragment(
        cls,
        value: Any,
        relevance_terms: set[str],
        *,
        path: str = "root",
        depth: int = 0,
    ) -> Any:
        """Recursively keep only JSON fragments likely needed by the next tool."""
        if depth > 6:
            return None

        if isinstance(value, dict):
            selected: dict[str, Any] = {}
            for key, child in value.items():
                child_path = f"{path}.{key}"
                child_fragment = cls._extract_relevant_json_fragment(
                    child,
                    relevance_terms,
                    path=child_path,
                    depth=depth + 1,
                )
                if cls._path_matches_relevance(child_path, key, relevance_terms):
                    if child_fragment is None:
                        if isinstance(child, (str, int, float, bool)) or child is None:
                            selected[key] = child
                        elif isinstance(child, list):
                            selected[key] = child[:3]
                        else:
                            selected[key] = child
                    else:
                        selected[key] = child_fragment
                elif child_fragment is not None:
                    selected[key] = child_fragment

            if selected:
                for aux_key in ("id", "name", "code", "slug", "title", "type", "status", "url"):
                    if aux_key in value and aux_key not in selected:
                        selected[aux_key] = value[aux_key]
                return selected

            identifier_subset = {
                key: item
                for key, item in value.items()
                if key in {"id", "name", "code", "slug", "title", "type", "status", "url"}
            }
            if identifier_subset and depth > 0:
                return identifier_subset
            return None

        if isinstance(value, list):
            selected_items: list[Any] = []
            for index, item in enumerate(value):
                item_path = f"{path}[{index}]"
                item_fragment = cls._extract_relevant_json_fragment(
                    item,
                    relevance_terms,
                    path=item_path,
                    depth=depth + 1,
                )
                if item_fragment is not None:
                    selected_items.append(item_fragment)
                elif isinstance(item, (str, int, float, bool)) and cls._text_matches_relevance(
                    str(item), relevance_terms
                ):
                    selected_items.append(item)
                if len(selected_items) >= 8:
                    break

            if selected_items:
                return selected_items

            if cls._text_matches_relevance(path, relevance_terms):
                preview: list[Any] = []
                for item in value[:3]:
                    if isinstance(item, dict):
                        preview.append(
                            {
                                key: item[key]
                                for key in ("id", "name", "code", "slug", "title", "type", "status")
                                if key in item
                            }
                        )
                    else:
                        preview.append(item)
                return preview or None
            return None

        if isinstance(value, (str, int, float, bool)) or value is None:
            text = "" if value is None else str(value)
            if cls._text_matches_relevance(path, relevance_terms) or cls._text_matches_relevance(
                text, relevance_terms
            ):
                return value
            return None

        return None

    @classmethod
    def _render_tool_context_section(
        cls,
        tool_name: str | None,
        payload: Any,
        relevance_terms: set[str],
        max_chars: int,
    ) -> str:
        """Render one previous tool/result section under a fixed character budget."""
        heading = f"## Tool: {tool_name}\n\n" if tool_name else ""

        candidate = payload
        if isinstance(candidate, str):
            stripped = candidate.strip()
            if stripped.startswith(("{", "[")):
                try:
                    candidate = json.loads(stripped)
                except Exception:
                    candidate = payload

        if isinstance(candidate, str):
            body = cls._trim_text_to_relevant_excerpt(candidate, relevance_terms, max_chars)
        else:
            try:
                full_text = json.dumps(candidate, ensure_ascii=False, default=str)
            except Exception:
                full_text = str(candidate)

            if len(full_text) <= max_chars:
                body = full_text
            else:
                reduced = cls._extract_relevant_json_fragment(candidate, relevance_terms)
                if reduced is None:
                    reduced = candidate
                try:
                    body = json.dumps(reduced, ensure_ascii=False, default=str)
                except Exception:
                    body = str(reduced)

                if len(body) > max_chars:
                    body = cls._clip_text(body, max_chars)

        rendered = f"{heading}{body}".strip()
        return cls._clip_text(rendered, max_chars + len(heading))

    @classmethod
    def _extract_previous_tool_payloads(
        cls,
        previous_results: list,
        tool_schema: dict | None = None,
        tool_description: str | None = None,
        tool_name: str | None = None,
        max_total_chars: int = _RAW_TOOL_CONTEXT_BUDGET_CHARS,
        max_section_chars: int = _RAW_TOOL_SECTION_BUDGET_CHARS,
    ) -> str:
        """Extract structured request payloads used by previous tools in the chain."""
        if not previous_results:
            return ""

        relevance_terms = cls._build_tool_relevance_terms(
            tool_name, tool_schema, tool_description
        )
        sections: list[tuple[str | None, Any]] = []
        for pr in previous_results:
            tool_payload = getattr(pr, "tool_payload", None)
            if tool_payload is not None:
                sections.append((getattr(pr, "tool_name", None), tool_payload))

            metadata = getattr(pr, "metadata", None) or {}
            tool_payload_results = (
                metadata.get("tool_payload_results")
                if isinstance(metadata, dict)
                else None
            )
            if isinstance(tool_payload_results, list):
                for entry in tool_payload_results:
                    if not isinstance(entry, dict):
                        continue
                    payload = entry.get("payload")
                    if payload is None:
                        continue
                    sections.append((entry.get("tool_name"), payload))

            tool_chain_results = (
                metadata.get("tool_chain_results")
                if isinstance(metadata, dict)
                else None
            )
            if isinstance(tool_chain_results, list):
                for entry in tool_chain_results:
                    if not isinstance(entry, dict):
                        continue
                    payload = entry.get("tool_payload")
                    if payload is None:
                        continue
                    sections.append((entry.get("tool_name"), payload))

        selected_parts: list[str] = []
        seen_sections: set[str] = set()
        used_chars = 0
        separator_chars = len("\n\n---\n\n")
        min_section_budget = min(_RAW_TOOL_MIN_SECTION_CHARS, max_total_chars)

        for section_tool_name, payload in reversed(sections):
            remaining = max_total_chars - used_chars
            if remaining < min_section_budget:
                break

            section_limit = min(max_section_chars, remaining)
            rendered = cls._render_tool_context_section(
                section_tool_name,
                payload,
                relevance_terms,
                section_limit,
            )
            if not rendered or rendered in seen_sections:
                continue

            selected_parts.append(rendered)
            seen_sections.add(rendered)
            used_chars += len(rendered) + (
                separator_chars if len(selected_parts) > 1 else 0
            )

        selected_parts.reverse()
        return "\n\n---\n\n".join(selected_parts) if selected_parts else ""

    @classmethod
    def _extract_raw_tool_outputs(
        cls,
        previous_results: list,
        tool_schema: dict | None = None,
        tool_description: str | None = None,
        tool_name: str | None = None,
        max_total_chars: int = _RAW_TOOL_CONTEXT_BUDGET_CHARS,
        max_section_chars: int = _RAW_TOOL_SECTION_BUDGET_CHARS,
    ) -> str:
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
        relevance_terms = cls._build_tool_relevance_terms(tool_name, tool_schema, tool_description)
        sections: list[tuple[str | None, Any]] = []
        for pr in previous_results:
            raw_result = getattr(pr, "raw_result", None)
            if raw_result is not None:
                sections.append((getattr(pr, "tool_name", None), raw_result))
            else:
                # Real StepResult from a previous step — preserve the original
                # output-string context first (this was the previously working
                # behaviour for payload generation).
                output = getattr(pr, "output", None) or ""
                if output:
                    sections.append((getattr(pr, "tool_name", None), output))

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
                        section_tool_name = tr.get("tool_name") if isinstance(tr, dict) else None
                        tool_output = tr.get("tool_output") if isinstance(tr, dict) else None
                        if tool_output:
                            sections.append((section_tool_name, tool_output))

                # Then append structured raw tool response dicts when available.
                tool_raw_results = (
                    metadata.get("tool_raw_results")
                    if isinstance(metadata, dict)
                    else None
                )
                if tool_raw_results and isinstance(tool_raw_results, list):
                    for tr in tool_raw_results:
                        section_tool_name = tr.get("tool_name") if isinstance(tr, dict) else None
                        raw = tr.get("raw") if isinstance(tr, dict) else None
                        if raw is not None:
                            sections.append((section_tool_name, raw))

        selected_parts: list[str] = []
        seen_sections: set[str] = set()
        used_chars = 0
        separator_chars = len("\n\n---\n\n")

        min_section_budget = min(_RAW_TOOL_MIN_SECTION_CHARS, max_total_chars)

        for section_tool_name, payload in reversed(sections):
            remaining = max_total_chars - used_chars
            if remaining < min_section_budget:
                break

            section_limit = min(max_section_chars, remaining)
            rendered = cls._render_tool_context_section(
                section_tool_name,
                payload,
                relevance_terms,
                section_limit,
            )
            if not rendered or rendered in seen_sections:
                continue

            selected_parts.append(rendered)
            seen_sections.add(rendered)
            used_chars += len(rendered) + (separator_chars if len(selected_parts) > 1 else 0)

        selected_parts.reverse()
        combined = "\n\n---\n\n".join(selected_parts) if selected_parts else ""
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
        previous_payloads = self._extract_previous_tool_payloads(
            previous_results,
            tool_schema=tool_schema,
            tool_description=tool_description,
            tool_name=tool_name,
        )

        # Raw JSON outputs let the LLM extract exact IDs/values from previous
        # tool responses (e.g. variant_id from workbench_list response).
        raw_outputs = self._extract_raw_tool_outputs(
            previous_results,
            tool_schema=tool_schema,
            tool_description=tool_description,
            tool_name=tool_name,
        )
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

        if previous_payloads:
            user_parts.extend([
                "",
                "## Payloads used in previous tool call(s) in this chain",
                "Use these payloads FIRST to reuse exact field values already selected or resolved earlier.",
                "If a required field is not present in these payloads, then inspect previous tool outputs.",
                previous_payloads,
            ])

        if raw_outputs:
            # Chain context available — instruct LLM to extract exact values from it.
            user_parts.extend([
                "",
                "## Raw output from previous tool(s) in this chain",
                "IMPORTANT: The reduced excerpts below contain the most relevant values found in prior tool outputs.",
                "Each section is prefixed with the tool name that produced it.",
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
                "- Reuse exact values from previous tool payloads before searching raw outputs.",
                "- Consider naming-convention matches: camelCase, snake_case, and partial",
                "  name matches all apply (hierarchyId ↔ hierarchy.id,",
                "  variantId ↔ variants[0].id, workbenchId ↔ workbench.id).",
                "- Use the tool description to infer dependencies on previous tool outputs.",
                "  If the description references fields produced by another tool, search",
                "  the raw output section for that tool first.",
                "- If the raw output contains a list/array, use the first or most",
                "  relevant item's value.",
                "- A value is 'available' if it appears ANYWHERE in the raw JSON, even",
                "  if deeply nested — do NOT claim it is missing.",
                "- Extract ALL required values from the raw JSON — do NOT invent values.",
                "- Match all required fields from the schema exactly.",
                "- Output raw JSON only — no markdown fences, no comments, no explanation.",
            ])
            system_content = (
                "You are a JSON payload generator for MCP tool calls. "
                "The raw JSON provided from the previous tool CONTAINS the values "
                "needed for the next tool call — your job is to locate them by "
                "scanning every level of the nested structure (objects, nested objects, "
                "arrays, array items). "
                "Always inspect prior tool payloads first and reuse exact values from them "
                "when possible; only if a field is missing there should you look into raw outputs. "
                "Use each schema field's name and description as semantic hints: "
                "e.g. a field 'hierarchyId' maps to the 'id' key inside a 'hierarchy' "
                "object or array item; 'variantId' maps to 'id' inside a variants array. "
                "Use the tool description to infer producer/consumer dependencies between "
                "tools, and prefer the raw output section whose tool heading matches that dependency. "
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
            f"context={'chain_payloads_then_raw' if previous_payloads or raw_outputs else 'step_description'}, "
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
            max_tokens=_PAYLOAD_GENERATION_MAX_TOKENS,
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
                ],
            }

        On any LLM failure, falls back to the heuristic _build_tool_arguments
        with an empty missing_fields list (so the existing schema-based HITL
        check in HITLDetector.detect() still catches gaps).
        """
        if not tool_schema:
            return {
                "arguments": {},
                "missing_fields": [],
            }

        schema_str = json.dumps(tool_schema, indent=2)
        previous_payloads = self._extract_previous_tool_payloads(
            previous_results,
            tool_schema=tool_schema,
            tool_description=tool_description,
            tool_name=tool_name,
        )
        raw_outputs = self._extract_raw_tool_outputs(
            previous_results,
            tool_schema=tool_schema,
            tool_description=tool_description,
            tool_name=tool_name,
        )
        prev_md = _extract_md_context(previous_results)

        # Detect fields the description explicitly prohibits auto-filling.
        # These will be injected into the LLM prompt as a hard rule AND enforced
        # post-LLM by stripping any auto-generated value and routing to HITL.
        hitl_mandate_fields = _extract_hitl_required_fields(tool_description or "")
        if hitl_mandate_fields:
            logger.info(
                f"[MCP-EXEC] Description-mandated HITL fields for '{tool_name}': "
                f"{hitl_mandate_fields}"
            )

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

        if previous_payloads:
            user_parts.extend(
                [
                    "",
                    "## Payloads used in previous tool call(s) in this chain",
                    "Check these payloads FIRST. Reuse exact field values from them whenever possible.",
                    "Only if a required field is still missing should you inspect previous tool outputs.",
                    previous_payloads,
                ]
            )

        if raw_outputs:
            user_parts.extend([
                "",
                "## Raw output from previous tool(s) in this chain",
                "IMPORTANT: Extract exact parameter values (IDs, names, etc.) "
                "directly from this data. Do NOT invent values.",
                "Each section is prefixed with the tool name that produced it.",
                raw_outputs,
            ])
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
                "respond with a JSON object containing exactly FOUR keys:",
                "",
                '1. "arguments": An object with all fields you CAN confidently fill '
                "from the context provided above.",
                "   - First try to fill fields by reusing exact values from previous tool payloads.",
                "   - If a field is not present in previous payloads, then inspect previous tool outputs.",
                "   - Extract exact values (IDs, names, URLs, etc.) from the raw tool "
                "outputs when available.",
                "   - Use the step description and each field's schema description to "
                "determine appropriate values when raw data is not available.",
                "   - Do NOT include fields where you would have to guess or invent values.",
                "",
                '2. "missing_fields": An array of objects for REQUIRED fields (listed in '
                'the schema\'s "required" array) that you CANNOT fill because the '
                "information is NOT present in any of the context above.",
                "   Each object must have:",
                '   - "name": the field name from the schema',
                '   - "type": the field type from the schema',
                '   - "description": the field description from the schema',
                '   - "reason": a brief explanation of why you cannot fill this field',
                '   - "suggestions": an optional array of 0-5 candidate values from the '
                "available context only. Each suggestion should be an object with ",
                '     "label", "value", and optional "reason".',
                '   - "allow_free_text": optional boolean. Use true unless the field '
                "must be chosen from a constrained set.",
                "",
                '3. "should_skip": true when the tool must NOT be called based on '
                "conditions stated in the tool description AND the available context. "
                "Use this when the description says things like 'ONLY call when X is null', "
                "'do not call if Y exists', 'skip if Z is already set', and the context "
                "shows those conditions are NOT met. Set to false otherwise.",
                '4. "skip_reason": a single clear sentence explaining why the tool should '
                "be skipped. Required when should_skip=true, otherwise null.",
                "",
                "Rules:",
                "- NEVER invent, guess, or hallucinate values for required fields.",
                "- A required field belongs in 'arguments' ONLY if you can point to the "
                "exact source value in the provided context (previous payloads or tool outputs). "
                "Empty strings, placeholders, and fabricated IDs are NOT valid values — "
                "treat them as missing.",
                "- If a required field's value is clearly available in the context, "
                "put it in arguments.",
                "- If a required field's value is NOT available in the context, "
                "put it in missing_fields — EVEN IF you could guess a plausible value.",
                "- CRITICAL: Read the tool description for conditional execution rules "
                "(e.g. 'ONLY call when digitalTwinJourneyUid is null'). If the condition "
                "is NOT satisfied based on previous tool outputs, you MUST set "
                "should_skip=true and explain in skip_reason. Do NOT ask the user — "
                "just skip the tool automatically.",
                "- Optional fields you cannot fill should simply be omitted — "
                "do NOT put them in missing_fields.",
                "- Suggestions must come only from the provided context or from schema enum values.",
                "- If no credible suggestions exist, return an empty suggestions array [].",
                "- If the missing_fields array is empty (all required fields can be "
                "filled), return an empty array [].",
                "- Output raw JSON only — no markdown fences, no comments, no "
                "explanation.",
            ]
        )

        # Inject a hard prohibition for any fields the description mandates
        # must be user-supplied.  This is the first line of defence — the LLM
        # should exclude them from arguments entirely.  Post-LLM enforcement
        # below removes them even if the LLM ignores this instruction.
        if hitl_mandate_fields:
            user_parts.append(
                f"\nCRITICAL OVERRIDE — the tool description explicitly forbids "
                f"auto-filling the following field(s): {hitl_mandate_fields}. "
                "You MUST NOT include them in 'arguments' under any circumstances "
                "— even if their values appear in previous tool outputs or payloads. "
                "Place them in 'missing_fields' so the user can provide them."
            )

        system_content = (
            "You are a precise tool payload analyzer for MCP tool calls. "
            "Given a tool's JSON schema, its description, and all available "
            "context (previous tool outputs, step description), you must: "
            "1) Determine whether the tool's preconditions are met — if the description "
            "says the tool should only run under specific conditions (e.g. 'ONLY call "
            "when X is null') and the context shows those conditions are NOT met, set "
            "should_skip=true immediately without asking the user. "
            "2) Fill argument fields with values extracted from the provided context. "
            "3) Identify REQUIRED arguments that need human input because the values "
            "are not available in the context. "
            "Always check previous tool payloads first and reuse exact values from them. "
            "Only when a field is not present in those payloads should you search previous tool outputs. "
            "Use the tool description to infer dependencies on specific previous tool outputs. "
            "Respond with a JSON object containing 'arguments', 'missing_fields', "
            "'should_skip', and 'skip_reason' keys. NEVER invent values — accuracy is "
            "critical. Output only raw JSON."
        )

        logger.info(
            f"[MCP-EXEC] LLM payload analysis for '{tool_name}': "
            f"context={'chain_payloads_then_raw' if previous_payloads or raw_outputs else 'step_description'}, "
            f"prev_results={len(previous_results)}"
        )

        try:
            connector = MCPConnector(
                tenant_config=self.tenant_config,
                transaction_id="payload-analyze",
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
            should_skip = bool(parsed.get("should_skip", False))
            skip_reason = parsed.get("skip_reason") or None

            if not isinstance(arguments, dict):
                arguments = {}
            if not isinstance(missing_fields, list):
                missing_fields = []
            if skip_reason is not None and not isinstance(skip_reason, str):
                skip_reason = str(skip_reason)

            if should_skip:
                logger.info(
                    f"[MCP-EXEC] LLM marked '{tool_name}' as skippable: "
                    f"{skip_reason or 'preconditions not met'}"
                )
                return {
                    "arguments": {},
                    "missing_fields": [],
                    "should_skip": True,
                    "skip_reason": skip_reason or "Tool preconditions not met based on available context.",
                }

            # Filter arguments to match schema-allowed keys and types
            arguments = self._filter_args_to_schema(arguments, tool_schema, tool_name)

            # Enforce description-mandated HITL fields: strip any LLM-generated
            # value even if the LLM ignored the critical override in the prompt.
            # The field will be caught by the safety-net / mandate loop below.
            for _hf in hitl_mandate_fields:
                if _hf in arguments:
                    del arguments[_hf]
                    logger.info(
                        f"[MCP-EXEC] Stripped '{_hf}' from auto-generated args for "
                        f"'{tool_name}' — tool description mandates user must provide it"
                    )

            # Validate missing_fields: only keep entries for truly required params
            valid_missing: list[dict] = []
            required_set = set(tool_schema.get("required", []))
            properties = tool_schema.get("properties", {})
            for mf in missing_fields:
                if isinstance(mf, dict) and mf.get("name") in required_set:
                    # Skip fields already present in arguments (LLM inconsistency)
                    if mf["name"] in arguments:
                        continue
                    # Enrich with schema info if LLM didn't provide it
                    prop = properties.get(mf["name"], {})
                    mf.setdefault("type", prop.get("type", "string"))
                    mf.setdefault("description", prop.get("description", ""))
                    mf["suggestions"] = _normalize_hitl_suggestions(
                        mf.get("suggestions", [])
                    )
                    mf["allow_free_text"] = bool(
                        mf.get("allow_free_text", not bool(prop.get("enum")))
                    )
                    if prop.get("enum"):
                        mf["enum"] = prop["enum"]
                        if not mf["suggestions"]:
                            mf["suggestions"] = [
                                {
                                    "label": str(option),
                                    "value": option,
                                    "reason": "Allowed enum value",
                                }
                                for option in prop["enum"]
                            ]
                    valid_missing.append(mf)

            # Safety net: catch required fields that the LLM silently skipped
            # (hallucinated a value that got dropped by type-coercion, or simply
            # omitted without flagging as missing).
            already_missing_names = {m["name"] for m in valid_missing}
            for req_field in required_set:
                if req_field not in arguments and req_field not in already_missing_names:
                    prop = properties.get(req_field, {})
                    new_mf: dict[str, Any] = {
                        "name": req_field,
                        "type": prop.get("type", "string"),
                        "description": prop.get("description", ""),
                        "reason": (
                            "Required value was not found in the available context "
                            "or was dropped during payload validation."
                        ),
                        "suggestions": [],
                        "allow_free_text": not bool(prop.get("enum")),
                    }
                    if prop.get("enum"):
                        new_mf["enum"] = prop["enum"]
                        new_mf["suggestions"] = [
                            {
                                "label": str(option),
                                "value": option,
                                "reason": "Allowed enum value",
                            }
                            for option in prop["enum"]
                        ]
                    valid_missing.append(new_mf)
                    logger.warning(
                        f"[MCP-EXEC] Required field '{req_field}' for '{tool_name}' "
                        "absent from filtered args — adding to missing_fields for HITL"
                    )

            # Guarantee every description-mandated HITL field is in valid_missing.
            # The strip above removed them from arguments; this ensures they are
            # always surfaced to the user regardless of the schema's required list.
            already_missing_mandate = {m["name"] for m in valid_missing}
            for hf in hitl_mandate_fields:
                if hf not in already_missing_mandate:
                    prop = properties.get(hf, {})
                    valid_missing.append({
                        "name": hf,
                        "type": prop.get("type", "string"),
                        "description": prop.get("description", ""),
                        "reason": (
                            "The tool description explicitly requires this field "
                            "to be provided by the user — it must never be auto-filled."
                        ),
                        "suggestions": [],
                        "allow_free_text": not bool(prop.get("enum")),
                    })
                    already_missing_mandate.add(hf)
                    logger.info(
                        f"[MCP-EXEC] Field '{hf}' for '{tool_name}' added to "
                        "missing_fields — tool description mandates HITL"
                    )

            # JSON-string field validation: for string fields that carry JSON
            # content, check that the generated value is valid, non-empty, and
            # contains all inner keys referenced in the field description.
            json_str_issues = self._find_json_string_field_issues(
                tool_name, arguments, tool_schema
            )
            already_flagged_names = {m["name"] for m in valid_missing}
            for issue in json_str_issues:
                if issue["name"] not in already_flagged_names:
                    valid_missing.append(issue)
                    already_flagged_names.add(issue["name"])

            logger.info(
                f"[MCP-EXEC] LLM analysis for '{tool_name}': "
                f"filled={list(arguments.keys())}, "
                f"missing={[m['name'] for m in valid_missing]}"
            )

            return {
                "arguments": arguments,
                "missing_fields": valid_missing,
                "should_skip": False,
                "skip_reason": None,
            }

        except Exception as exc:
            logger.warning(
                f"[MCP-EXEC] LLM payload analysis failed for '{tool_name}': {exc}. "
                "Falling back to heuristic _build_tool_arguments."
            )
            # Fallback: use existing _build_tool_arguments (no missing_fields)
            fallback_args = await self._build_tool_arguments(
                tool_name=tool_name,
                tool_description=tool_description,
                tool_schema=tool_schema,
                step=step,
                previous_results=previous_results,
            )
            return {
                "arguments": fallback_args,
                "missing_fields": [],
                "should_skip": False,
                "skip_reason": None,
            }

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
            tools = connector._fetch_mcp_tools()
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

"""
ConversationSummarizer — TEMPORARY local conversation summarization.

================================ TEMPORARY ================================
This module is a stop-gap. The UI currently sends a `conversation_summary`
object whose `.summary` text is not good enough for downstream payload
preparation (it drops critical values such as Figma/GitHub URLs, cloud
provider, tech stack, tokens, etc.).

Since the UI already sends the FULL conversation history on every request,
we build our OWN summary from that history here. The generated summary
contains:
  1. A brief narrative summary of the conversation, and
  2. A "Critical Extracted Details" section preserving the exact keywords
     and values (Figma URLs, GitHub URLs, cloud providers, tech stack,
     tokens, repositories, etc.) that downstream payload preparation relies
     on.

REVERT once the UI produces an adequate summary:
  - Delete this file.
  - Set IH_LOCAL_CONV_SUMMARY=false (or restore the inline call in
    journey_builder_service.py).
==========================================================================
"""

import json
import logging
import os
import re
from typing import TYPE_CHECKING, Any

from core.mcp_connector import MCPConnector
from models.chat_completion import ChatCompletionRequest, ChatMessage

if TYPE_CHECKING:
    from models.tenant_config import TenantConfig

logger = logging.getLogger(__name__)

# Upper bound on the transcript text fed to the LLM. Regex extraction always
# runs on the FULL transcript first, so truncation never loses URLs/tokens.
_MAX_TRANSCRIPT_CHARS = 48_000

# Deterministic safety-net extractors. The LLM may omit or mangle exact
# values; these guarantee critical artifacts are preserved verbatim.
_TRAILING = r"[\s)>\]\"'.,;]"
_FIGMA_URL_RE = re.compile(rf"https?://(?:www\.)?figma\.com/(?:{_TRAILING}*?[^\s)>\]\"']+)", re.IGNORECASE)
_GITHUB_URL_RE = re.compile(r"https?://(?:www\.)?github\.com/[^\s)>\]\"']+", re.IGNORECASE)
_GENERIC_URL_RE = re.compile(r"https?://[^\s)>\]\"']+", re.IGNORECASE)
_TOKEN_RE = re.compile(r"(?:base64|rawtoken):[^\s|]+", re.IGNORECASE)


def _dedupe(values: list[str]) -> list[str]:
    """Return values with duplicates removed, preserving first-seen order."""
    seen: set[str] = set()
    out: list[str] = []
    for v in values:
        if not isinstance(v, str):
            continue
        key = v.strip()
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(key)
    return out


class ConversationSummarizer:
    """Build a brief summary + critical-keyword extract from a conversation.

    TEMPORARY helper — see module docstring.
    """

    def __init__(self, model: str | None = None):
        # Use the dedicated summarization model (cheaper/faster) by default.
        self.model = model or os.getenv("SUMMARIZATION_MODEL", "bedrock-claude-haiku-4-5")

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------
    async def generate(
        self,
        messages: list[ChatMessage],
        tenant_config: "TenantConfig",
        transaction_id: str | None = None,
    ) -> str | None:
        """Generate a local conversation summary string.

        Returns the formatted summary text, or None when there is nothing
        to summarize or the LLM call fails (so the caller can fall back to
        the UI-provided summary).
        """
        transcript = self._build_transcript(messages)
        if not transcript.strip():
            logger.info("[CONV-SUMMARIZER] Empty transcript — skipping local summary")
            return None

        # Deterministic extraction on the FULL transcript (pre-truncation).
        regex_extracted = self._regex_extract(transcript)

        # LLM summary + semantic extraction.
        llm_result = await self._llm_summarize(
            transcript, tenant_config, transaction_id
        )

        if llm_result is None and not any(regex_extracted.values()):
            logger.warning(
                "[CONV-SUMMARIZER] LLM failed and no regex artifacts — "
                "falling back to UI summary"
            )
            return None

        output = self._format_output(llm_result or {}, regex_extracted)
        logger.info(
            "[CONV-SUMMARIZER] Built local conversation summary (len=%d, "
            "figma=%d, github=%d, urls=%d, tokens=%d)",
            len(output),
            len(regex_extracted.get("figma_urls", [])),
            len(regex_extracted.get("github_urls", [])),
            len(regex_extracted.get("other_urls", [])),
            len(regex_extracted.get("tokens_secrets", [])),
        )
        return output

    # ------------------------------------------------------------------
    # Transcript building
    # ------------------------------------------------------------------
    @staticmethod
    def _build_transcript(messages: list[ChatMessage]) -> str:
        """Render all conversation messages (every role) into labeled text."""
        if not messages:
            return ""

        role_label = {
            "user": "User",
            "assistant": "Assistant",
            "system": "System",
            "tool": "Tool",
        }

        lines: list[str] = []
        for msg in messages:
            role = getattr(msg, "role", "") or ""
            try:
                content = msg.text_content
            except Exception:
                content = ""
            content = (content or "").strip()
            if not content:
                continue
            label = role_label.get(role, role.capitalize() or "Message")
            lines.append(f"[{label}]\n{content}")

        transcript = "\n\n".join(lines)

        # Keep head + tail when the transcript is very large so both the
        # original requirements (often at the start) and the latest turns
        # are preserved for the LLM.
        if len(transcript) > _MAX_TRANSCRIPT_CHARS:
            head = transcript[: _MAX_TRANSCRIPT_CHARS // 2]
            tail = transcript[-_MAX_TRANSCRIPT_CHARS // 2 :]
            transcript = f"{head}\n\n...[transcript truncated]...\n\n{tail}"

        return transcript

    # ------------------------------------------------------------------
    # Deterministic extraction
    # ------------------------------------------------------------------
    @staticmethod
    def _regex_extract(transcript: str) -> dict[str, list[str]]:
        """Extract URLs and token-like values verbatim from the transcript."""
        figma = _dedupe([m.rstrip(".,;)\"'>") for m in _FIGMA_URL_RE.findall(transcript)])
        github = _dedupe([m.rstrip(".,;)\"'>") for m in _GITHUB_URL_RE.findall(transcript)])
        tokens = _dedupe(_TOKEN_RE.findall(transcript))

        all_urls = _dedupe([m.rstrip(".,;)\"'>") for m in _GENERIC_URL_RE.findall(transcript)])
        figma_set = set(figma)
        github_set = set(github)
        other_urls = [u for u in all_urls if u not in figma_set and u not in github_set]

        return {
            "figma_urls": figma,
            "github_urls": github,
            "other_urls": other_urls,
            "tokens_secrets": tokens,
        }

    # ------------------------------------------------------------------
    # LLM summarization
    # ------------------------------------------------------------------
    async def _llm_summarize(
        self,
        transcript: str,
        tenant_config: "TenantConfig",
        transaction_id: str | None,
    ) -> dict[str, Any] | None:
        """Call the LLM to produce a brief summary + semantic extraction."""
        system_prompt = (
            "You are a conversation analyzer for an enterprise automation "
            "platform. You are given the full conversation between a user and "
            "the assistant. Your job is to produce (1) a brief, faithful "
            "summary of what the user wants and the key context provided, and "
            "(2) a structured extraction of every CRITICAL value mentioned "
            "anywhere in the conversation, because these values are later used "
            "to build tool/agent payloads.\n\n"
            "CRITICAL RULES:\n"
            "- NEVER invent, guess, or hallucinate values. Only extract what is "
            "literally present in the conversation.\n"
            "- Preserve exact values verbatim (URLs, IDs, tokens, paths, branch "
            "names, region names, etc.) — do NOT paraphrase or reformat them.\n"
            "- Capture details the user provided as context even if they seem "
            "minor (e.g. specific stack, cloud provider, repository, branch, "
            "credentials, file names, environment).\n"
            "- Output ONLY a single raw JSON object — no markdown fences, no "
            "commentary."
        )

        user_prompt = (
            "Conversation transcript:\n"
            "===================================================\n"
            f"{transcript}\n"
            "===================================================\n\n"
            "Respond with a JSON object EXACTLY in this shape:\n"
            "{\n"
            '  "summary": "<concise 3-8 sentence summary of the conversation '
            'and what the user is trying to achieve>",\n'
            '  "key_facts": ["<important detail>", "..."],\n'
            '  "extracted": {\n'
            '    "figma_urls": [],\n'
            '    "github_urls": [],\n'
            '    "other_urls": [],\n'
            '    "cloud_providers": [],\n'
            '    "tech_stack": [],\n'
            '    "repositories": [],\n'
            '    "branches": [],\n'
            '    "tokens_secrets": [],\n'
            '    "other_critical_values": []\n'
            "  }\n"
            "}\n\n"
            "Every array may be empty if nothing applies. Do not omit any key."
        )

        request = ChatCompletionRequest(
            model=self.model,
            messages=[
                ChatMessage(role="system", content=system_prompt),
                ChatMessage(role="user", content=user_prompt),
            ],
            temperature=0.0,
            max_tokens=1500,
            stream=False,
        )

        try:
            connector = MCPConnector(
                tenant_config=tenant_config,
                transaction_id=transaction_id or "conv-summarizer",
                product_caller="conversation_summarizer",
                include_mcp_tools=False,
            )
            response = await connector.chat_completion(request)
        except Exception as exc:  # noqa: BLE001 — never break the caller
            logger.warning(
                "[CONV-SUMMARIZER] LLM call failed: %s", exc, exc_info=True
            )
            return None

        raw = self._extract_text(response).strip()
        if not raw:
            logger.warning("[CONV-SUMMARIZER] LLM returned empty content")
            return None

        # Strip any markdown fences the model may have added.
        if raw.startswith("```"):
            raw = raw.strip("`")
            if raw.lower().startswith("json"):
                raw = raw[4:]
            raw = raw.strip()

        try:
            parsed = json.loads(raw)
        except (json.JSONDecodeError, ValueError):
            # Salvage the first {...} block if extra prose slipped in.
            match = re.search(r"\{.*\}", raw, re.DOTALL)
            if not match:
                logger.warning(
                    "[CONV-SUMMARIZER] Could not parse LLM JSON: %r", raw[:300]
                )
                return None
            try:
                parsed = json.loads(match.group(0))
            except (json.JSONDecodeError, ValueError):
                logger.warning(
                    "[CONV-SUMMARIZER] Could not parse salvaged JSON: %r",
                    raw[:300],
                )
                return None

        if not isinstance(parsed, dict):
            return None
        return parsed

    @staticmethod
    def _extract_text(response: Any) -> str:
        """Pull plain text from a ChatCompletionResponse."""
        try:
            choices = response.choices
            if not choices:
                return ""
            message = choices[0].message
            content = message.content
        except Exception:
            return ""
        if content is None:
            return ""
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            return " ".join(
                block.get("text", "")
                for block in content
                if isinstance(block, dict)
            )
        return str(content)

    # ------------------------------------------------------------------
    # Output formatting
    # ------------------------------------------------------------------
    def _format_output(
        self,
        llm_result: dict[str, Any],
        regex_extracted: dict[str, list[str]],
    ) -> str:
        """Combine LLM summary + extraction with regex safety-net values."""
        parts: list[str] = ["# Conversation Summary"]

        summary = llm_result.get("summary")
        if isinstance(summary, str) and summary.strip():
            parts.append(summary.strip())

        key_facts = llm_result.get("key_facts")
        if isinstance(key_facts, list):
            facts = _dedupe([str(f) for f in key_facts if f])
            if facts:
                parts.append("## Key Facts")
                parts.extend(f"- {f}" for f in facts)

        llm_extracted = llm_result.get("extracted")
        if not isinstance(llm_extracted, dict):
            llm_extracted = {}

        # Merge LLM-extracted with deterministic regex extraction.
        def _merged(key: str) -> list[str]:
            llm_vals = llm_extracted.get(key)
            llm_list = llm_vals if isinstance(llm_vals, list) else []
            return _dedupe(
                [str(v) for v in llm_list if v]
                + regex_extracted.get(key, [])
            )

        sections = [
            ("Figma URLs", _merged("figma_urls")),
            ("GitHub URLs", _merged("github_urls")),
            ("Repositories", _merged("repositories")),
            ("Branches", _merged("branches")),
            ("Cloud Providers", _merged("cloud_providers")),
            ("Tech Stack", _merged("tech_stack")),
            ("Tokens / Secrets", _merged("tokens_secrets")),
            ("Other URLs", _merged("other_urls")),
            ("Other Critical Values", _merged("other_critical_values")),
        ]

        detail_lines: list[str] = []
        for label, values in sections:
            if values:
                detail_lines.append(f"- **{label}:** {', '.join(values)}")

        if detail_lines:
            parts.append("## Critical Extracted Details")
            parts.extend(detail_lines)

        return "\n\n".join(parts).strip()


# Module-level singleton for convenience.
_conversation_summarizer: ConversationSummarizer | None = None


def get_conversation_summarizer() -> ConversationSummarizer:
    """Return a shared ConversationSummarizer instance."""
    global _conversation_summarizer
    if _conversation_summarizer is None:
        _conversation_summarizer = ConversationSummarizer()
    return _conversation_summarizer

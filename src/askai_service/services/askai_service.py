"""Ask AI orchestrator.

Ties together Enterprise Memory retrieval, prompt assembly and streaming LLM
answer generation, emitting ask-mode-style SSE events along the way:

    1. ``journey_source`` event  — EM-grounded vs LLM fallback + sufficiency
    2. ``askai_response`` event   — declared response format (default ``md``)
    3. ``content`` events         — streamed answer chunks
    4. ``[DONE]``                 — terminal marker
"""

from __future__ import annotations

import json
import logging
import os
from collections.abc import AsyncIterator
from functools import lru_cache
from pathlib import Path
from typing import Any

import httpx

from askai_service.config import get_llm_config
from askai_service.models.askai import AskAiRequest
from askai_service.services.em_search_client import (
    AskAiRetrieval,
    EnterpriseMemorySearchClient,
)
from askai_service.services.query_router import QueryRouter
from askai_service.util import sse_events
from askai_service.util.llm_config import resolve_litellm_config, resolve_model

logger = logging.getLogger(__name__)

_CONTEXT_START = "[ASK AI CONTEXT START]"
_CONTEXT_END = "[ASK AI CONTEXT END]"


def _preview(text: str, limit: int = 300) -> str:
    """Return a single-line, length-capped preview of ``text`` for logging."""
    flat = " ".join(str(text).split())
    return flat if len(flat) <= limit else f"{flat[:limit]}… ({len(flat)} chars)"


@lru_cache(maxsize=1)
def _load_skill() -> str:
    """Load the Ask AI system prompt from ``skills/ask_ai.md``."""
    repo_root = Path(__file__).resolve().parent.parent.parent.parent
    skill_path = repo_root / "skills" / "ask_ai.md"
    try:
        return skill_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        logger.error("[ASKAI] skill file not found at %s", skill_path)
        return "You are Ask AI, an enterprise knowledge assistant. Answer the user's question."


def _load_tenant_config(tenant_id: str) -> Any | None:
    """Best-effort load of the tenant config (None when unavailable)."""
    try:
        from repositories.tenant_config_repository import TenantConfigRepository

        return TenantConfigRepository().get_tenant_config(tenant_id)
    except Exception as exc:  # noqa: BLE001 — degrade to env-based config
        logger.warning("[ASKAI] tenant config unavailable for %s: %s", tenant_id, exc)
        return None


class AskAiService:
    """Streaming Ask AI orchestration."""

    def __init__(
        self,
        em_client: EnterpriseMemorySearchClient | None = None,
        query_router: QueryRouter | None = None,
    ) -> None:
        self._em_client = em_client or EnterpriseMemorySearchClient()
        self._query_router = query_router or QueryRouter()
        self._llm_config = get_llm_config()

    def invalidate_query_route_cache(self) -> int:
        """Flush the query→route semantic cache; returns keys removed."""
        return self._query_router.invalidate()

    def _build_system_prompt(self, retrieval: AskAiRetrieval) -> str:
        """Compose the system prompt: skill + injected EM context (if any)."""
        skill = _load_skill()
        if not retrieval.has_context:
            return skill

        max_chars = int(self._llm_config.get("max_context_chars", 50000))
        blocks: list[str] = []
        used = 0
        for idx, chunk in enumerate(retrieval.chunks, start=1):
            piece = f"--- Chunk {idx} ---\n{chunk}"
            if used + len(piece) > max_chars:
                break
            blocks.append(piece)
            used += len(piece)

        context = "\n\n".join(blocks)
        return f"{skill}\n\n{_CONTEXT_START}\n{context}\n{_CONTEXT_END}\n"

    async def stream_answer(
        self,
        request: AskAiRequest,
        tenant_id: str,
        subject_token: str | None = None,
        trace_id: str | None = None,
        transaction_id: str | None = None,
        product_caller: str | None = None,
    ) -> AsyncIterator[str]:
        """Run retrieval + streaming answer generation, yielding SSE frames."""
        # 1. Resolve which EM collection/nodeset to search. Caller-supplied
        #    values win; anything missing is auto-resolved from the query.
        route = await self._query_router.resolve(
            query=request.query,
            tenant_id=tenant_id,
            subject_token=subject_token,
            collection_id=request.collection_id,
            app_id=request.app_id,
            trace_id=trace_id,
            transaction_id=transaction_id,
            product_caller=product_caller,
        )
        logger.info(
            "[ASKAI] route resolved — collection=%s, app_id=%s, source=%s",
            route.collection_id or "-",
            route.app_id or "-",
            route.source,
        )

        # 2. Retrieve context from Enterprise Memory (only when a collection is
        #    known — otherwise degrade to an LLM-only answer).
        if route.collection_id:
            retrieval = await self._em_client.search(
                query=request.query,
                collection_id=route.collection_id,
                app_id=route.app_id,
                conversation_id=request.conversation_id,
                tenant_id=tenant_id,
                subject_token=subject_token,
                trace_id=trace_id,
                transaction_id=transaction_id,
                product_caller=product_caller,
            )
        else:
            retrieval = AskAiRetrieval()

        logger.info(
            "[ASKAI] query=%r | EM has_context=%s, chunk_count=%d",
            request.query,
            retrieval.has_context,
            retrieval.chunk_count,
        )
        for idx, chunk in enumerate(retrieval.chunks, start=1):
            logger.debug("[ASKAI] EM chunk %d: %s", idx, _preview(chunk))

        # 3. Emit source/sufficiency + response-format events (ask-mode style).
        yield sse_events.source_event(
            context_sufficient=retrieval.has_context,
            chunk_count=retrieval.chunk_count,
            conversation_id=request.conversation_id,
            collection_id=route.collection_id,
            app_id=route.app_id,
        )
        default_format = self._llm_config.get(
            "default_response_format", sse_events.DEFAULT_RESPONSE_FORMAT
        )
        yield sse_events.response_format_event(default_format)

        # 4. Build the prompt and stream the LLM answer.
        tenant_config = _load_tenant_config(tenant_id)
        system_prompt = self._build_system_prompt(retrieval)
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": request.query},
        ]

        try:
            async for frame in self._stream_llm(messages, tenant_config):
                yield frame
        except Exception as exc:  # noqa: BLE001 — surface a clean error frame
            logger.error("[ASKAI] LLM streaming failed: %s", exc, exc_info=True)
            yield sse_events.error_event("Failed to generate a response.")

        yield sse_events.done_event()

    async def _stream_llm(
        self, messages: list[dict[str, str]], tenant_config: Any | None
    ) -> AsyncIterator[str]:
        """Stream content chunks from the LiteLLM proxy as SSE content events."""
        litellm_url, api_key = resolve_litellm_config(tenant_config)
        model = resolve_model(tenant_config, self._llm_config.get("model"))
        url = f"{litellm_url}/chat/completions"

        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "max_tokens": int(self._llm_config.get("max_tokens", 2000)),
            "temperature": float(self._llm_config.get("temperature", 0.2)),
            "stream": True,
        }
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        timeout = httpx.Timeout(float(os.getenv("ASKAI_LLM_TIMEOUT", "120")), connect=10.0)
        logger.info("[ASKAI] calling LLM — model=%s, url=%s", model, url)
        answer_parts: list[str] = []
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("POST", url, json=payload, headers=headers) as resp:
                if resp.status_code != 200:
                    body = (await resp.aread()).decode("utf-8", "ignore")
                    logger.warning("[ASKAI] LLM proxy status=%s: %s", resp.status_code, body[:200])
                    yield sse_events.error_event("Language model request failed.")
                    return

                async for line in resp.aiter_lines():
                    content = _parse_delta(line)
                    if content:
                        answer_parts.append(content)
                        yield sse_events.content_event(content)

        answer = "".join(answer_parts)
        logger.info("[ASKAI] LLM answer (%d chars): %s", len(answer), _preview(answer, 2000))


def _parse_delta(line: str) -> str | None:
    """Extract ``choices[0].delta.content`` from an OpenAI-style SSE line."""
    if not line or not line.startswith("data:"):
        return None
    data = line[len("data:"):].strip()
    if not data or data == "[DONE]":
        return None
    try:
        chunk = json.loads(data)
    except json.JSONDecodeError:
        return None
    try:
        delta = chunk["choices"][0].get("delta", {})
    except (KeyError, IndexError, TypeError):
        return None
    content = delta.get("content")
    return content if isinstance(content, str) and content else None

"""
Document Retrieval Service
Retrieves document content from Enterprise Memory API using ingestion IDs.
Uses conversation summarization to create intelligent search queries for RAG retrieval.
"""

import os
import logging
import asyncio
import aiohttp
import requests
from typing import List, Optional, TYPE_CHECKING
from dataclasses import dataclass
from fastapi import HTTPException

from models.chat_completion import DocumentReference, ChatMessage

if TYPE_CHECKING:
    from models.tenant_config import TenantConfig

logger = logging.getLogger(__name__)

# Prompt for conversation summarization — centralised in prompts module
from prompts.summarization import SUMMARIZATION_PROMPT  # noqa: E402


@dataclass
class DocumentContent:
    """Retrieved document content"""

    ingestion_id: str
    document_name: Optional[str]
    document_type: Optional[str]
    content: str  # Extracted text content from the document
    metadata: Optional[dict] = None  # Additional metadata from the API


@dataclass
class AskModeRouterDecision:
    """Parsed output from the ask-mode router LLM call."""

    decision: str = ""  # "RETRIEVE" or "NO_SEARCH"
    sources: list = None  # list[str] — source names selected by router
    query: str = ""

    def __post_init__(self):
        if self.sources is None:
            self.sources = []


class DocumentRetrievalService:
    """
    Service to retrieve document content from Enterprise Memory API

    Enterprise Memory API (http://enterprise-memory-alb-637400013.us-east-1.elb.amazonaws.com):
    - POST {base_url}/v1/retrieval
    - Required Headers:
        - tenant-id: Tenant ID (e.g., EMtenant1)
        - classification-context: Classification context (e.g., SOP)
        - language: Language code
        - authorization: Auth token (optional, future provisioned)
    - Response: JSON with 'content' field

    Configuration via environment variables:
    - DOCUMENT_API_BASE_URL: Base URL of the Enterprise Memory API
    - DOCUMENT_API_TENANT_ID: Tenant ID for the API
    - DOCUMENT_API_CLASSIFICATION_CONTEXT: Classification context (default: SOP)
    - DOCUMENT_API_LANGUAGE: Language code (default: en)
    - DOCUMENT_API_KEY: API key for authorization (optional)
    - DOCUMENT_API_TIMEOUT: Request timeout in seconds (default: 30)
    """

    def __init__(
        self,
        tenant_config: Optional["TenantConfig"] = None,
        api_base_url: Optional[str] = None,
        tenant_id: Optional[str] = None,
        classification_context: Optional[str] = None,
        language: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: Optional[int] = None,
    ):
        """
        Initialize the document retrieval service

        Args:
            tenant_config: Tenant configuration with LiteLLM proxy URL and API key
            api_base_url: Base URL of the Enterprise Memory API
            tenant_id: Tenant ID for the API (required header)
            classification_context: Classification context (required header)
            language: Language code (required header)
            api_key: API key for authorization (optional)
            timeout: Request timeout in seconds
        """
        # Store tenant config for LiteLLM access
        self.tenant_config = tenant_config

        # Enterprise Memory API configuration
        self.api_base_url = api_base_url or os.getenv(
            "DOCUMENT_API_BASE_URL",
            "http://enterprise-memory-alb-637400013.us-east-1.elb.amazonaws.com",
        )
        self.tenant_id = tenant_id or os.getenv("DOCUMENT_API_TENANT_ID", "EMtenant1")
        self.classification_context = classification_context or os.getenv(
            "DOCUMENT_API_CLASSIFICATION_CONTEXT", "sop"
        )
        self.language = language or os.getenv("DOCUMENT_API_LANGUAGE", "en")
        self.api_key = api_key or os.getenv("DOCUMENT_API_KEY")
        self.timeout = timeout or int(os.getenv("DOCUMENT_API_TIMEOUT", "30"))

        # Summarization model (configurable via env var)
        # Default to gpt-5-mini which is available in most LiteLLM configurations
        self.summarization_model = os.getenv("SUMMARIZATION_MODEL", "gpt-5-mini")

        # Log initialization (LiteLLM URL will be from tenant config when available)
        litellm_url_display = (
            tenant_config.litellm_proxy_url
            if tenant_config
            else "from tenant config at runtime"
        )
        logger.info(
            f"DocumentRetrievalService initialized - "
            f"URL: {self.api_base_url}, tenant: {self.tenant_id}, "
            f"context: {self.classification_context}, language: {self.language}, "
            f"LiteLLM: {litellm_url_display}"
        )

    def _get_litellm_config(
        self, tenant_config: Optional["TenantConfig"] = None
    ) -> tuple:
        """
        Get LiteLLM configuration from tenant config or fallback to env vars

        Args:
            tenant_config: Optional tenant config to use (overrides instance config)

        Returns:
            Tuple of (litellm_url, litellm_api_key)
        """
        config = tenant_config or self.tenant_config

        if config:
            return (config.litellm_proxy_url.rstrip("/"), config.litellm_api_key or "")

        # Fallback to environment variables
        return (
            os.getenv(
                "LITELLM_PROXY_URL",
                "http://litellm-alb-16342650.us-east-1.elb.amazonaws.com",
            ).rstrip("/"),
            os.getenv("LITELLM_API_KEY", ""),
        )

    def _get_headers(self, em_token: str | None = None, trace_id: str | None = None, product_caller: str | None = None) -> dict:
        """Build headers for Enterprise Memory API requests.

        Args:
            em_token: Pre-resolved Bearer token (from ``resolve_em_token``).
                      When provided, takes precedence over ``self.api_key``.
            trace_id: Incoming trace ID for distributed tracing.
            product_caller: Calling team/product identifier.
        """
        import uuid as _uuid

        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "tenant-id": self.tenant_id,
            "classification-context": self.classification_context,
            "language": self.language,
            "x-productCaller": product_caller or "integration-hub",
            "x-transactionId": str(_uuid.uuid4()),
            "trace-id": trace_id or str(_uuid.uuid4()),
        }

        if em_token:
            headers["authorization"] = f"Bearer {em_token}"
        elif self.api_key:
            headers["authorization"] = self.api_key

        return headers

    async def summarize_conversation(
        self,
        messages: List[ChatMessage],
        tenant_config: Optional["TenantConfig"] = None,
    ) -> str:
        """
        Summarize the conversation to create an intelligent search query.
        Uses LiteLLM (from tenant config) to generate a focused summary for RAG retrieval.

        Args:
            messages: List of conversation messages (user and assistant)
            tenant_config: Optional tenant config with LiteLLM settings

        Returns:
            A search query string summarizing the conversation context
        """
        if not messages:
            return ""

        # Build conversation text from USER messages only (simpler, avoids content policy issues)
        user_messages = []
        for msg in messages:
            if msg.role == "user" and msg.content:
                content = msg.content.strip()
                if len(content) > 5:  # Skip very short messages like "hi", "ok"
                    user_messages.append(content[:500])  # Limit each message

        if not user_messages:
            return ""

        # Use last 5 user messages — label them so the prompt can distinguish
        # the latest question from earlier context.
        recent = user_messages[-5:]
        labelled: list[str] = []
        for i, text in enumerate(recent):
            if i < len(recent) - 1:
                labelled.append(f"[Earlier] {text}")
            else:
                labelled.append(f"[LATEST] {text}")
        conversation_text = "\n".join(labelled)

        # Create the summarization prompt
        prompt = SUMMARIZATION_PROMPT.format(conversation=conversation_text)

        logger.info(f"Summarizing {len(user_messages)} user messages for search query")

        try:
            # Get LiteLLM config from tenant config (loaded from DB)
            litellm_url, litellm_api_key = self._get_litellm_config(tenant_config)

            # Call LiteLLM for summarization
            url = f"{litellm_url}/chat/completions"
            headers = {"Content-Type": "application/json"}
            if litellm_api_key:
                headers["Authorization"] = f"Bearer {litellm_api_key}"

            payload = {
                "model": self.summarization_model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 500,  # Increased to allow for reasoning + output
                "temperature": 0.1,  # Very low temperature for direct output
            }

            # Make synchronous request (run in executor for async compatibility)
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: requests.post(url, json=payload, headers=headers, timeout=30),
            )

            if response.status_code != 200:
                logger.warning(
                    f"Summarization failed: {response.status_code} - {response.text[:200]}"
                )
                return self._fallback_search_query(messages)

            result = response.json()
            search_query = (
                result.get("choices", [{}])[0].get("message", {}).get("content", "")
            )

            if search_query and search_query.strip():
                logger.info(f"[SEARCH QUERY GENERATED] {search_query.strip()}")
                return search_query.strip()
            else:
                # Model returned empty content (possibly used all tokens for reasoning)
                logger.warning(
                    f"LLM returned empty content, using fallback. Response: {result.get('usage', {})}"
                )
                return self._fallback_search_query(messages)

        except Exception as e:
            logger.error(f"Summarization error: {str(e)}")
            return self._fallback_search_query(messages)

    def _fallback_search_query(self, messages: List[ChatMessage]) -> str:
        """
        Fallback method to create search query from user messages
        when LLM summarization fails. Extracts key terms intelligently.
        """
        # Collect all user message content
        user_contents = []
        for msg in messages:
            if msg.role == "user" and msg.content:
                # Skip very short messages like "hi", "yes", etc.
                content = msg.content.strip()
                if len(content) > 10:
                    user_contents.append(content)

        if not user_contents:
            return ""

        # Extract key-value pairs (like "Client Name: apex")
        key_values = []
        for content in user_contents:
            lines = content.split("\n")
            for line in lines:
                if ":" in line:
                    # Extract the value part
                    parts = line.split(":", 1)
                    if len(parts) == 2 and len(parts[1].strip()) > 0:
                        key_values.append(parts[1].strip())

        # Combine key values with last meaningful user message
        if key_values:
            search_terms = " ".join(key_values[-5:])  # Last 5 key-value pairs
            logger.info(f"[FALLBACK SEARCH QUERY] {search_terms[:200]}...")
            return search_terms[:500]

        # If no key-values, use last user message
        combined = " ".join(user_contents[-2:])
        logger.info(f"[FALLBACK SEARCH QUERY] {combined[:200]}...")
        return combined[:500]

    def _build_router_conversation_text(self, messages: List["ChatMessage"]) -> str:
        """Build conversation text for the router prompt with recency-weighted truncation.

        User messages are never truncated — they are short and encode intent directly.
        Assistant messages are truncated based on recency so that entity names introduced
        anywhere in a recent response are captured for coreference resolution.

        Turns beyond position 10 (from the end) are dropped entirely.
        Messages that contain "ASK MODE CONTEXT" are injection blocks, not real turns —
        skip them so the router sees only genuine conversation history.

        Recency tiers (counting from the most recent turn pair):
          Turns 1–2 (most recent):  assistant up to 3000 chars
          Turns 3–6:                assistant up to 1000 chars
          Turns 7–10:               assistant up to 300 chars
        """
        # Collect eligible turns in chronological order.
        # Skip system messages — the skill prompt is injected before this method
        # is called and would otherwise appear as a fake [Assistant] turn.
        eligible: list[ChatMessage] = []
        for msg in messages:
            if msg.role == "system":
                continue
            if not msg.content:
                continue
            content = (
                msg.content
                if isinstance(msg.content, str)
                else " ".join(
                    b.get("text", "") for b in msg.content if isinstance(b, dict)
                )
            ).strip()
            if not content:
                continue
            if "ASK MODE CONTEXT" in content:
                continue
            eligible.append(msg)

        # Take the last 10 messages
        recent = eligible[-10:]

        # Determine assistant char limits per position from the end
        # Position 0 = most recent message
        def _assistant_limit(pos_from_end: int) -> int:
            if pos_from_end <= 1:
                return 3000
            if pos_from_end <= 5:
                return 1000
            return 300

        turns: list[str] = []
        total = len(recent)
        for i, msg in enumerate(recent):
            pos_from_end = total - 1 - i
            content = (
                msg.content
                if isinstance(msg.content, str)
                else " ".join(
                    b.get("text", "") for b in msg.content if isinstance(b, dict)
                )
            ).strip()

            if msg.role == "user":
                turns.append(f"[User] {content}")
            else:
                limit = _assistant_limit(pos_from_end)
                turns.append(f"[Assistant] {content[:limit]}")

        return "\n".join(turns)

    def _parse_router_response(
        self, response_text: str, available_source_names: list[str]
    ) -> "AskModeRouterDecision":
        """Parse the JSON output from the router LLM.

        Expected format (compact, single JSON object):
          {"decision": "RETRIEVE", "sources": ["arc"], "query": "..."}
          {"decision": "NO_SEARCH"}

        The parser is tolerant of any preamble text before the JSON object —
        it extracts from the first ``{`` to the last ``}`` and passes that to
        ``json.loads``.  Source names are validated against ``available_source_names``
        and any invented names are silently dropped.
        """
        import json as _json

        text = response_text.strip()

        # Extract the JSON object — handles preamble or trailing text
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            logger.warning(
                "[ASK_MODE_ROUTER] No JSON object found in response — falling back. "
                "Raw output: %r",
                text[:200],
            )
            return self._router_fallback(available_source_names, "")

        try:
            data = _json.loads(text[start : end + 1])
        except _json.JSONDecodeError as exc:
            logger.warning(
                "[ASK_MODE_ROUTER] JSON parse error (%s) — falling back. Raw: %r",
                exc,
                text[:200],
            )
            return self._router_fallback(available_source_names, "")

        decision = str(data.get("decision", "")).strip().upper()

        if not decision:
            logger.warning("[ASK_MODE_ROUTER] Missing 'decision' field — falling back")
            return self._router_fallback(available_source_names, "")

        if decision == "NO_SEARCH":
            return AskModeRouterDecision(decision="NO_SEARCH")

        # RETRIEVE path — validate sources
        raw_sources = data.get("sources", [])
        if isinstance(raw_sources, str):
            # Guard against model outputting sources as a comma-separated string
            raw_sources = [s.strip() for s in raw_sources.split(",") if s.strip()]
        valid_sources = [s for s in raw_sources if s in available_source_names]

        if not valid_sources:
            logger.warning(
                "[ASK_MODE_ROUTER] No valid sources after filtering (got %r, available %r) — falling back",
                raw_sources,
                available_source_names,
            )
            return self._router_fallback(available_source_names, str(data.get("query", "")))

        return AskModeRouterDecision(
            decision="RETRIEVE",
            sources=valid_sources,
            query=str(data.get("query", "")),
        )

    def _router_fallback(
        self, available_source_names: list[str], query: str
    ) -> "AskModeRouterDecision":
        """Return a safe fallback decision: RETRIEVE all sources with the provided query.

        Never returns NO_SEARCH — when the router fails, always attempt retrieval.
        """
        return AskModeRouterDecision(
            decision="RETRIEVE",
            sources=list(available_source_names),
            query=query,
        )

    async def resolve_ask_mode_router(
        self,
        messages: List["ChatMessage"],
        available_source_names: list[str],
        tenant_config: Optional["TenantConfig"] = None,
    ) -> "AskModeRouterDecision":
        """Single LLM call that decides intent, source selection, and search query.

        Returns an ``AskModeRouterDecision`` with ``decision``, ``sources``,
        and ``query`` fields.

        On any failure (LLM error, parse failure, empty output) the method falls back
        to RETRIEVE across all available sources rather than failing silently.
        """
        if not messages:
            return self._router_fallback(available_source_names, "")

        from prompts.ask_mode_router import ASK_MODE_ROUTER_PROMPT

        conversation_text = self._build_router_conversation_text(messages)
        if not conversation_text:
            return self._router_fallback(available_source_names, "")

        # Use replace rather than .format() — user messages can contain literal
        # { } characters (JSON, code snippets) which cause KeyError in str.format().
        prompt = ASK_MODE_ROUTER_PROMPT.replace("{conversation}", conversation_text)

        logger.info(
            "[ASK_MODE_ROUTER] Routing %d message(s), sources=%r",
            len(messages),
            available_source_names,
        )

        try:
            litellm_url, litellm_api_key = self._get_litellm_config(tenant_config)
            url = f"{litellm_url}/chat/completions"
            headers = {"Content-Type": "application/json"}
            if litellm_api_key:
                headers["Authorization"] = f"Bearer {litellm_api_key}"

            payload = {
                "model": self.summarization_model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 200,
                "temperature": 0.0,
            }

            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: requests.post(url, json=payload, headers=headers, timeout=30),
            )

            if response.status_code != 200:
                logger.warning(
                    "[ASK_MODE_ROUTER] LLM call failed: %d — %s",
                    response.status_code,
                    response.text[:200],
                )
                return self._router_fallback(available_source_names, self._fallback_search_query(messages))

            result = response.json()
            output = (
                result.get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
                .strip()
            )

            if not output:
                logger.warning("[ASK_MODE_ROUTER] LLM returned empty output — falling back")
                return self._router_fallback(available_source_names, self._fallback_search_query(messages))

            logger.info("[ASK_MODE_ROUTER] Raw output: %s", output[:200])
            decision = self._parse_router_response(output, available_source_names)

            # If the router decided RETRIEVE but produced no query (missing QUERY line
            # or parse failure), generate a heuristic fallback query rather than
            # sending an empty string to Enterprise Memory.
            if decision.decision == "RETRIEVE" and not decision.query:
                decision.query = self._fallback_search_query(messages)
                logger.warning(
                    "[ASK_MODE_ROUTER] RETRIEVE with empty query — using fallback: %r",
                    decision.query[:120],
                )

            logger.info(
                "[ASK_MODE_ROUTER] decision=%s sources=%r query=%r",
                decision.decision,
                decision.sources,
                decision.query[:120] if decision.query else "",
            )
            return decision

        except Exception as e:
            logger.error("[ASK_MODE_ROUTER] Error: %s", e, exc_info=True)
            return self._router_fallback(available_source_names, self._fallback_search_query(messages))

    async def retrieve_document(
        self,
        document_ref: DocumentReference,
        search_query: str = "",
        similarity_percentage: int = 15,
        em_token: str | None = None,
        trace_id: str | None = None,
        product_caller: str | None = None,
    ) -> DocumentContent:
        """
        Retrieve a single document from the Enterprise Memory API using RAG

        Endpoint: POST {base_url}/v1/retrieval

        Args:
            document_ref: Document reference with ingestion_id and optional metadata
            search_query: Summarized conversation context for semantic search
            similarity_percentage: Minimum similarity threshold (default: 15)
            em_token: Pre-resolved Bearer token (from ``resolve_em_token``)

        Returns:
            DocumentContent with extracted text content

        Raises:
            HTTPException: If document retrieval fails
        """
        ingestion_id = document_ref.ingestion_id

        # Build URL: POST {base_url}/v1/retrieval
        base_url = self.api_base_url.rstrip("/")
        url = f"{base_url}/v1/retrieval"

        logger.info(
            f"Retrieving document: {ingestion_id} from {url} "
            f"(api=POST /v1/retrieval, tenant: {self.tenant_id}, context: {self.classification_context}, "
            f"search_query: {search_query[:100]}..., "
            f"trace_id: {trace_id}, product_caller: {product_caller})"
        )

        try:
            async with aiohttp.ClientSession() as session:
                # POST request with full RAG retrieval payload
                payload = {
                    "search_query": search_query,
                    "next_token": 1,
                    "chunk_limit": 50,  # Increased from 50
                    "ingestion_id": ingestion_id,
                    "filter_criteria": {"similarity_percentage": similarity_percentage},
                }

                # Log the full request for debugging
                import json

                async with session.post(
                    url,
                    json=payload,
                    headers=self._get_headers(em_token, trace_id=trace_id, product_caller=product_caller),
                    timeout=aiohttp.ClientTimeout(total=self.timeout),
                ) as response:
                    if response.status == 404:
                        raise HTTPException(
                            status_code=404,
                            detail=f"Document not found: {ingestion_id}",
                        )

                    if response.status != 200:
                        error_text = await response.text()
                        logger.error(
                            f"Enterprise Memory API error: {response.status} - {error_text}"
                        )
                        raise HTTPException(
                            status_code=response.status,
                            detail=f"Failed to retrieve document {ingestion_id}: {error_text}",
                        )

                    # Parse response
                    data = await response.json()

                    # Log response structure for debugging
                    total_results = data.get("total_results", 0)
                    chunks_count = (
                        len(data.get("chunks", []))
                        if isinstance(data.get("chunks"), list)
                        else 0
                    )
                    logger.info(
                        f"API Response: total_results={total_results}, chunks_count={chunks_count}"
                    )

                    # Extract content from response
                    content = self._extract_content(data)
                    metadata = self._extract_metadata(data)

                    logger.info(
                        f"Successfully retrieved document: {ingestion_id}, "
                        f"content length: {len(content)} chars"
                    )

                    return DocumentContent(
                        ingestion_id=ingestion_id,
                        document_name=document_ref.document_name
                        or data.get("name")
                        or data.get("filename"),
                        document_type=document_ref.document_type
                        or data.get("type")
                        or data.get("mime_type"),
                        content=content,
                        metadata=metadata,
                    )

        except aiohttp.ClientError as e:
            logger.error(f"Network error retrieving document {ingestion_id}: {str(e)}")
            raise HTTPException(
                status_code=503,
                detail=f"Failed to connect to Enterprise Memory API: {str(e)}",
            )
        except asyncio.TimeoutError:
            logger.error(f"Timeout retrieving document {ingestion_id}")
            raise HTTPException(
                status_code=504, detail=f"Timeout retrieving document {ingestion_id}"
            )

    def _extract_content(self, api_response: dict) -> str:
        """
        Extract text content from Enterprise Memory API response

        Enterprise Memory API returns chunked responses:
        {
            "chunks": [
                {"chunk_id": "0", "chunk_text": "...", "file_name": "...", ...},
                {"chunk_id": "1", "chunk_text": "...", ...}
            ],
            "metadata": {...}
        }

        We extract and combine all chunk_text values.

        Args:
            api_response: JSON response from the Enterprise Memory API

        Returns:
            Combined text content from all chunks
        """
        # ✅ PRIMARY: Handle Enterprise Memory API chunked responses
        # Response format: { "chunks": [{ "chunk_text": "...", ... }] }
        if "chunks" in api_response:
            chunks = api_response["chunks"]

            # Log chunk info for debugging
            logger.info(
                f"Found 'chunks' field with {len(chunks) if isinstance(chunks, list) else 'non-list'} items"
            )

            if isinstance(chunks, list) and len(chunks) > 0:
                texts = []

                # Sort chunks by chunk_id if available for proper ordering
                try:
                    sorted_chunks = sorted(
                        chunks, key=lambda x: int(x.get("chunk_id", 0))
                    )
                except (ValueError, TypeError):
                    sorted_chunks = chunks

                for chunk in sorted_chunks:
                    if isinstance(chunk, dict):
                        # Enterprise Memory uses 'chunk_text' field
                        chunk_text = (
                            chunk.get("chunk_text")
                            or chunk.get("text")
                            or chunk.get("content")
                            or ""
                        )
                        if chunk_text:
                            texts.append(str(chunk_text).strip())
                    elif isinstance(chunk, str):
                        texts.append(chunk.strip())

                if texts:
                    combined_text = "\n\n".join(texts)
                    logger.info(
                        f"Extracted {len(texts)} chunks, combined length: {len(combined_text)} chars"
                    )
                    return combined_text
                else:
                    logger.warning(
                        f"Chunks array has {len(chunks)} items but no text extracted. First chunk keys: {list(chunks[0].keys()) if chunks else 'empty'}"
                    )
            elif isinstance(chunks, list) and len(chunks) == 0:
                logger.warning(
                    "Chunks array is empty - no matching content found for search query"
                )
                return ""

        # Fallback: Direct content fields
        content_fields = [
            "content",
            "text",
            "extracted_text",
            "body",
            "document_content",
            "raw_text",
            "parsed_text",
        ]

        for field in content_fields:
            if field in api_response and api_response[field]:
                value = api_response[field]
                if isinstance(value, str):
                    return value
                if isinstance(value, dict):
                    return value.get("content", value.get("text", str(value)))

        # Nested structures
        nested_paths = [
            ("data", "content"),
            ("data", "text"),
            ("document", "content"),
            ("document", "text"),
            ("result", "content"),
            ("result", "text"),
            ("response", "content"),
        ]

        for path in nested_paths:
            obj = api_response
            for key in path:
                if isinstance(obj, dict) and key in obj:
                    obj = obj[key]
                else:
                    obj = None
                    break
            if obj and isinstance(obj, str):
                return obj

        # Handle results array
        if "results" in api_response and isinstance(api_response["results"], list):
            results = api_response["results"]
            if results and isinstance(results[0], dict):
                return self._extract_content(results[0])

        # If no standard field found, log warning and return stringified response
        logger.warning(
            f"Could not find standard content field in API response. Keys: {list(api_response.keys())}"
        )
        return str(api_response)

    def _extract_metadata(self, api_response: dict) -> dict:
        """
        Extract metadata from Enterprise Memory API response

        Enterprise Memory API response format:
        {
            "chunks": [...],
            "metadata": {
                "ingestion_id": "...",
                "tenant_id": "...",
                "classification_context": "...",
                "language": "...",
                "collection_name": "..."
            }
        }

        Args:
            api_response: JSON response from the API

        Returns:
            Metadata dictionary
        """
        metadata = {}

        # ✅ PRIMARY: Extract from 'metadata' field (Enterprise Memory API format)
        if "metadata" in api_response and isinstance(api_response["metadata"], dict):
            metadata.update(api_response["metadata"])

        # Also extract top-level fields
        top_level_keys = [
            "search_query",
            "total_results",
            "current_page",
            "chunks_per_page",
            "total_pages",
        ]
        for key in top_level_keys:
            if key in api_response:
                metadata[key] = api_response[key]

        # Extract file_name from first chunk if available
        if "chunks" in api_response and api_response["chunks"]:
            first_chunk = api_response["chunks"][0]
            if isinstance(first_chunk, dict):
                if "file_name" in first_chunk:
                    metadata["file_name"] = first_chunk["file_name"]
                if "ingestion_id" in first_chunk:
                    metadata["chunk_ingestion_id"] = first_chunk["ingestion_id"]

        # Fallback: Try other common metadata field names
        other_metadata_fields = [
            "meta",
            "document_metadata",
            "file_metadata",
            "properties",
        ]
        for field in other_metadata_fields:
            if field in api_response and isinstance(api_response[field], dict):
                metadata.update(api_response[field])

        # Build metadata from other top-level fields
        metadata_keys = [
            "id",
            "ingestion_id",
            "document_id",
            "filename",
            "name",
            "type",
            "mime_type",
            "size",
            "file_size",
            "created_at",
            "updated_at",
            "uploaded_at",
            "page_count",
            "pages",
            "source",
            "status",
        ]

        for key in metadata_keys:
            if key in api_response and key not in metadata:
                metadata[key] = api_response[key]

        return metadata

    async def retrieve_documents(
        self,
        document_refs: List[DocumentReference],
        messages: Optional[List[ChatMessage]] = None,
        similarity_percentage: int = 15,
        tenant_config: Optional["TenantConfig"] = None,
        subject_token: Optional[str] = None,
    ) -> List[DocumentContent]:
        """
        Retrieve multiple documents in parallel using conversation-aware search.

        The conversation is summarized using LiteLLM (from tenant config) to create
        an intelligent search query that helps the RAG system return the most
        relevant document chunks.

        Args:
            document_refs: List of document references with ingestion_ids
            messages: Conversation messages to summarize for search context
            similarity_percentage: Minimum similarity threshold (default: 15)
            tenant_config: Tenant configuration with LiteLLM proxy URL and API key
            subject_token: Incoming JWT for OBO token exchange (Keycloak enabled)
                           or ignored when Keycloak is disabled (falls back to
                           ``EM_STATIC_TOKEN``).

        Returns:
            List of DocumentContent objects with relevant chunks
        """
        if not document_refs:
            return []

        logger.info(
            f"Retrieving {len(document_refs)} document(s) with conversation-aware search"
        )

        # Resolve the EM Bearer token once for all document retrievals
        from auth.keycloak import resolve_em_token

        audience = os.getenv(
            "TOKEN_EXCHANGE_AUDIENCES", "enterprise-memory-backend-core"
        )
        em_token = resolve_em_token(subject_token, audience)

        # Step 1: Summarize conversation to create search query (using tenant's LiteLLM)
        search_query = ""
        if messages:
            search_query = await self.summarize_conversation(messages, tenant_config)
            if search_query:
                logger.info(f"[SEARCH QUERY] {search_query[:300]}...")
        else:
            logger.warning("No messages provided - using empty search query")

        # Step 2: Retrieve all documents concurrently with the search query
        tasks = [
            self.retrieve_document(ref, search_query, similarity_percentage, em_token, trace_id=None, product_caller=None)
            for ref in document_refs
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Process results, log errors but continue with successful retrievals
        documents = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(
                    f"Failed to retrieve document {document_refs[i].ingestion_id}: {result}"
                )
                # Don't raise - continue with other documents
                continue
            documents.append(result)

        if not documents and results:
            # All retrievals failed - raise the first exception
            for result in results:
                if isinstance(result, Exception):
                    raise result

        logger.info(
            f"Successfully retrieved {len(documents)} out of {len(document_refs)} documents"
        )
        return documents

    def _sanitize_content(self, content: str) -> str:
        """
        Sanitize document content to remove problematic characters
        that might cause JSON parsing or LLM API errors

        Args:
            content: Raw document content

        Returns:
            Sanitized content safe for JSON and LLM APIs
        """
        if not content:
            return ""

        # Remove null bytes and other control characters (except newlines/tabs)
        import re

        content = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]", "", content)

        # Normalize unicode whitespace to regular spaces
        content = re.sub(
            r"[\u00a0\u1680\u2000-\u200b\u202f\u205f\u3000\ufeff]", " ", content
        )

        # Replace problematic unicode characters
        content = content.replace("\u2028", "\n")  # Line separator
        content = content.replace("\u2029", "\n")  # Paragraph separator

        # Collapse multiple newlines to max 2
        content = re.sub(r"\n{3,}", "\n\n", content)

        # Collapse multiple spaces to single space
        content = re.sub(r" {2,}", " ", content)

        return content.strip()

    def format_documents_for_context(
        self, documents: List[DocumentContent], max_chars_per_doc: Optional[int] = None
    ) -> str:
        """
        Format retrieved documents as context string for LLM injection

        Args:
            documents: List of retrieved document contents
            max_chars_per_doc: Optional limit on characters per document

        Returns:
            Formatted string suitable for injection into conversation context
        """
        if not documents:
            return ""

        context_parts = ["[DOCUMENT CONTEXT START]"]

        for doc in documents:
            # Sanitize content to remove problematic characters
            content = self._sanitize_content(doc.content)

            # Truncate if needed
            if max_chars_per_doc and len(content) > max_chars_per_doc:
                content = content[:max_chars_per_doc] + "\n... [content truncated]"

            # Use simpler format without XML tags to avoid parsing issues
            doc_name = (doc.document_name or "unnamed").replace('"', "'")
            doc_section = f"""
--- Document: {doc_name} ---
{content}
--- End Document ---"""
            context_parts.append(doc_section)

        context_parts.append("[DOCUMENT CONTEXT END]")

        return "\n".join(context_parts)


# Singleton instance for reuse
_document_service: Optional[DocumentRetrievalService] = None


def get_document_retrieval_service() -> DocumentRetrievalService:
    """Get or create singleton document retrieval service instance"""
    global _document_service
    if _document_service is None:
        _document_service = DocumentRetrievalService()
    return _document_service

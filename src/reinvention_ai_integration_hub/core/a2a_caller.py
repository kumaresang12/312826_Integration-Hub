"""
A2A Protocol Caller — Agent Card-Driven Dynamic Dispatch
=========================================================

A generic, protocol-compliant caller for **any** A2A agent.  Three layers:

Layer 1 — **Discovery** (Agent Card)
    Fetch ``/.well-known/agent.json`` to obtain the schema contract.

Layer 2 — **JSON-RPC Envelope**
    Every A2A call is wrapped in a standard JSON-RPC 2.0 payload.
    The envelope never changes; only ``params`` differs.

Layer 3 — **Schema-Aware Message Builder**
    Build ``params`` dynamically.  The message shape is agent-specific:
    some agents expect ``{"kind": "text", ...}`` parts, others expect
    ``{"kind": "data", "data": {...}}`` with fully custom fields.
    The builder adapts to whatever the agent card or input_schema
    prescribes — it never hardcodes a single params layout.

Real-world examples this supports:

    # API Generation Agent — structured data part
    {"method": "message/send", "params": {"message": {"role": "user",
      "messageId": "...", "parts": [{"kind": "data",
        "data": {"input": "...", "session_id": "..."}}]}}}

    # BRD Analyzer Agent — different data fields
    {"method": "message/send", "params": {"message": {"role": "user",
      "messageId": "...", "parts": [{"kind": "data",
        "data": {"prompt": "...", "file_base64": "..."}}]}}}

    # Plain text agent — simple text part
    {"method": "message/send", "params": {"message": {"role": "user",
      "messageId": "...", "parts": [{"kind": "text", "text": "..."}]}}}

Usage::

    caller = A2ACaller(timeout=300)

    # Simple text input
    result = await caller.send_message(
        agent_base_url="https://agent.example.com",
        user_input="Summarise quarterly earnings",
    )

    # Structured data input (agent-specific fields)
    result = await caller.send_message(
        agent_base_url="https://agent.example.com",
        data={"prompt": "Analyse this BRD", "file_base64": "<b64>"},
    )
"""

import json
import logging
import uuid
from typing import Any, Callable, Dict, List, Optional

import httpx

logger = logging.getLogger(__name__)

# Well-known endpoint defined by the A2A spec.
_WELL_KNOWN_PATH = "/.well-known/agent.json"

# Optional per-request signer: (method, url, headers, body_bytes) -> extra headers.
# Used for request-aware auth such as AWS SigV4 where the signature depends on
# the exact serialized request body.
RequestSigner = Callable[[str, str, Dict[str, str], bytes], Dict[str, str]]


class A2ACallerError(Exception):
    """Base error for A2A caller operations."""


class A2ACardResolutionError(A2ACallerError):
    """Could not fetch or parse the remote agent card."""


class A2ASkillNotFoundError(A2ACallerError):
    """Requested skill does not exist on the agent card."""


class A2AJsonRpcError(A2ACallerError):
    """The remote agent returned a JSON-RPC error response."""

    def __init__(self, code: int, message: str, data: Any = None):
        self.code = code
        self.rpc_message = message
        self.data = data
        super().__init__(f"A2A JSON-RPC Error [{code}]: {message}")


def _merge_stream_result_chunks(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Merge streamed JSON-RPC result chunks into one result object.

    Streaming A2A endpoints often emit many events with partial ``artifact`` /
    ``message`` payloads and ``append: true`` markers. This helper preserves
    those chunks so downstream extraction can concatenate text/data naturally.
    """
    merged: Dict[str, Any] = {}
    artifacts: List[Dict[str, Any]] = []
    messages: List[Dict[str, Any]] = []

    for chunk in results:
        if not isinstance(chunk, dict):
            continue

        artifact = chunk.get("artifact")
        if isinstance(artifact, dict):
            artifacts.append(artifact)

        chunk_artifacts = chunk.get("artifacts")
        if isinstance(chunk_artifacts, list):
            artifacts.extend(a for a in chunk_artifacts if isinstance(a, dict))

        message = chunk.get("message")
        if isinstance(message, dict):
            messages.append(message)

        chunk_messages = chunk.get("messages")
        if isinstance(chunk_messages, list):
            messages.extend(m for m in chunk_messages if isinstance(m, dict))

        if isinstance(chunk.get("status"), dict):
            merged["status"] = chunk["status"]

        for key, value in chunk.items():
            if key in {
                "artifact",
                "artifacts",
                "message",
                "messages",
                "status",
                "append",
            }:
                continue
            merged[key] = value

    if artifacts:
        merged["artifacts"] = artifacts
    if messages:
        merged["messages"] = messages

    return merged


def _parse_streaming_jsonrpc_response(raw: str) -> Dict[str, Any]:
    """Parse SSE/NDJSON JSON-RPC responses from streaming A2A endpoints."""
    envelopes: List[Dict[str, Any]] = []

    for line in (raw or "").splitlines():
        stripped = line.strip()
        if not stripped:
            continue

        payload = ""
        if stripped.startswith("data:"):
            payload = stripped[5:].strip()
            if not payload or payload == "[DONE]":
                continue
        elif stripped.startswith("{"):
            payload = stripped
        else:
            # Ignore SSE control lines such as "event:" / "id:".
            continue

        try:
            parsed = json.loads(payload)
        except Exception:
            continue

        if isinstance(parsed, dict):
            envelopes.append(parsed)

    if not envelopes:
        raise ValueError("Streaming response did not contain JSON-RPC data events")

    for env in envelopes:
        err = env.get("error")
        if err:
            raise A2AJsonRpcError(
                code=err.get("code", -1),
                message=err.get("message", "Unknown error"),
                data=err.get("data"),
            )

    result_chunks: List[Dict[str, Any]] = []
    for env in envelopes:
        result = env.get("result")
        if isinstance(result, dict):
            result_chunks.append(result)

    if not result_chunks:
        # Return last envelope to keep behavior deterministic even when a
        # provider omits "result" in intermediate events.
        return envelopes[-1]

    last = envelopes[-1]
    merged_result = _merge_stream_result_chunks(result_chunks)
    return {
        "jsonrpc": last.get("jsonrpc", "2.0"),
        "id": last.get("id"),
        "result": merged_result,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Layer 1 — Discovery
# ─────────────────────────────────────────────────────────────────────────────


async def fetch_agent_card(
    agent_base_url: str,
    *,
    client: Optional[httpx.AsyncClient] = None,
    timeout: float = 15.0,
    request_signer: Optional[RequestSigner] = None,
) -> Dict[str, Any]:
    """Fetch the A2A agent card from the well-known endpoint.

    Tries ``/.well-known/agent.json`` first (A2A spec), then falls back
    to ``/.well-known/agent-card.json`` (LiteLLM convention).

    Returns the raw card dict so callers can inspect any extension fields
    the agent may expose.

    When ``request_signer`` is provided, each discovery GET is signed
    (e.g. AWS SigV4 for Bedrock AgentCore).
    """
    base = agent_base_url.rstrip("/")
    paths = [_WELL_KNOWN_PATH, "/.well-known/agent-card.json"]

    own_client = client is None
    if own_client:
        client = httpx.AsyncClient(timeout=timeout)

    try:
        for path in paths:
            url = f"{base}{path}"
            try:
                get_headers: Dict[str, str] = {}
                if request_signer:
                    get_headers = dict(request_signer("GET", url, {}, b""))
                resp = await client.get(url, headers=get_headers or None)
                if resp.status_code == 200:
                    card = resp.json()
                    logger.info(
                        f"[A2A-DISCOVERY] Fetched agent card from {url} "
                        f"(agent={card.get('name', 'unknown')})"
                    )
                    return card
            except Exception as exc:
                logger.debug(f"[A2A-DISCOVERY] Failed to fetch {url}: {exc}")
                continue

        raise A2ACardResolutionError(
            f"Could not fetch agent card from {base} " f"(tried {', '.join(paths)})"
        )
    finally:
        if own_client:
            await client.aclose()


# ─────────────────────────────────────────────────────────────────────────────
# Layer 2 — Generic JSON-RPC 2.0 Envelope
# ─────────────────────────────────────────────────────────────────────────────


async def call_a2a_jsonrpc(
    agent_base_url: str,
    method: str,
    params: Dict[str, Any],
    *,
    headers: Optional[Dict[str, str]] = None,
    client: Optional[httpx.AsyncClient] = None,
    timeout: float = 620.0,
    request_signer: Optional[RequestSigner] = None,
) -> Any:
    """Send a JSON-RPC 2.0 request to an A2A agent and return ``result``.

    The envelope is always::

        {
            "jsonrpc": "2.0",
            "id": "<uuid>",
            "method": "<method>",
            "params": { ... }
        }

    When ``request_signer`` is provided, the JSON-RPC body is serialized to
    bytes, signed (e.g. AWS SigV4), and posted verbatim so the signature
    matches the transmitted body.

    Raises :class:`A2AJsonRpcError` when the response contains an
    ``error`` object.
    """
    rpc_id = str(uuid.uuid4())
    payload = {
        "jsonrpc": "2.0",
        "id": rpc_id,
        "method": method,
        "params": params,
    }

    request_headers = {"Content-Type": "application/json"}
    if headers:
        request_headers.update(headers)

    # POST to the agent URL — do NOT append trailing slash as some
    # agents (e.g. O2C tasks/send) return 307 when called with trailing /
    url = agent_base_url.rstrip("/")

    own_client = client is None
    if own_client:
        client = httpx.AsyncClient(timeout=timeout)

    try:
        logger.info(f"[A2A-RPC] POST {url} method={method} id={rpc_id}")
        logger.info(f"[A2A-RPC] Headers: {json.dumps(request_headers, default=str)}")
        logger.info(f"[A2A-RPC] Body: {json.dumps(payload, default=str)}")

        if request_signer:
            # Sign the exact serialized body bytes we will transmit.
            body_bytes = json.dumps(payload).encode("utf-8")
            signed = request_signer("POST", url, request_headers, body_bytes)
            request_headers.update(signed)
            resp = await client.post(
                url, content=body_bytes, headers=request_headers
            )
        else:
            resp = await client.post(url, json=payload, headers=request_headers)
        resp.raise_for_status()

        content_type = (resp.headers.get("content-type") or "").lower()
        response_text = resp.text or ""

        try:
            data = resp.json()
        except Exception as exc:
            is_stream_payload = (
                method == "message/stream"
                or "text/event-stream" in content_type
                or "application/x-ndjson" in content_type
                or response_text.lstrip().startswith("data:")
            )
            if not is_stream_payload:
                logger.error(
                    "[A2A-RPC] Non-JSON response from %s (content-type=%s): %s",
                    url,
                    content_type,
                    response_text[:500],
                )
                raise

            logger.info(
                "[A2A-RPC] Parsing streaming response from %s (content-type=%s)",
                url,
                content_type or "unknown",
            )
            try:
                data = _parse_streaming_jsonrpc_response(response_text)
            except Exception as parse_exc:
                logger.error(
                    "[A2A-RPC] Failed parsing streaming response from %s: %s; body=%s",
                    url,
                    parse_exc,
                    response_text[:1000],
                )
                raise

        # JSON-RPC error handling
        if "error" in data and data["error"]:
            err = data["error"]
            raise A2AJsonRpcError(
                code=err.get("code", -1),
                message=err.get("message", "Unknown error"),
                data=err.get("data"),
            )

        logger.info(f"[A2A-RPC] Response OK for id={rpc_id}")
        return data.get("result")

    finally:
        if own_client:
            await client.aclose()


# ─────────────────────────────────────────────────────────────────────────────
# Layer 3 — Schema-Aware Message Builder
# ─────────────────────────────────────────────────────────────────────────────


def _resolve_skill(
    card: Dict[str, Any],
    skill_id: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Find a skill on the agent card by ID or return the first one."""
    skills: List[Dict[str, Any]] = card.get("skills", [])
    if not skills:
        return None
    if skill_id:
        for s in skills:
            if s.get("id") == skill_id or s.get("name") == skill_id:
                return s
        return None
    # Default to first skill
    return skills[0]


def build_message_params(
    user_input: Optional[str] = None,
    *,
    data: Optional[Dict[str, Any]] = None,
    message_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Build ``message/send`` params from user input or structured data.

    The A2A ``message/send`` params structure is::

        {
            "message": {
                "role": "user",
                "messageId": "<uuid>",
                "parts": [ ... ]
            }
        }

    Parts are built based on what the caller provides:

    - **text input only** (``user_input``)::

          {"kind": "text", "text": "<user_input>"}

    - **structured data** (``data`` dict)::

          {"kind": "data", "data": { ... }}

    - **both** — two parts: a text part followed by a data part.

    This function is intentionally minimal: it builds the *message*
    envelope and lets the caller decide what goes into ``data``.
    """
    parts: List[Dict[str, Any]] = []

    if user_input and data:
        # Both text and structured data — two parts
        parts.append({"kind": "text", "text": user_input})
        parts.append({"kind": "data", "data": data})
    elif data:
        # Structured data only (e.g. BRD Analyzer, API Gen agents)
        parts.append({"kind": "data", "data": data})
    elif user_input:
        # Plain text only
        parts.append({"kind": "text", "text": user_input})
    else:
        raise ValueError("Either user_input or data must be provided")

    params: Dict[str, Any] = {
        "message": {
            "role": "user",
            "messageId": message_id or f"msg-{uuid.uuid4().hex[:12]}",
            "parts": parts,
        },
    }
    return params


def build_task_params(
    user_input: Optional[str] = None,
    *,
    data: Optional[Dict[str, Any]] = None,
    task_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Build ``tasks/send`` params from user input or structured data.

    The A2A ``tasks/send`` params structure is::

        {
            "id": "<task_id>",
            "metadata": {
                "params": { ... }
            }
        }

    The ``metadata.params`` dict contains the agent's input fields
    (matching its input_schema). When only ``user_input`` is provided,
    it is placed in a ``text`` field.
    """
    tid = task_id or f"task-{uuid.uuid4().hex[:12]}"

    if data:
        input_params = data
    elif user_input:
        input_params = {"text": user_input}
    else:
        raise ValueError("Either user_input or data must be provided")

    params: Dict[str, Any] = {
        "id": tid,
        "metadata": {
            "params": input_params,
        },
    }
    return params


# ─────────────────────────────────────────────────────────────────────────────
# High-Level Orchestrator
# ─────────────────────────────────────────────────────────────────────────────

# Default JSON-RPC method used by the A2A spec for sending messages.
DEFAULT_A2A_METHOD = "message/send"


class A2ACaller:
    """Stateless, high-level A2A caller that combines all three layers.

    Parameters
    ----------
    timeout : float
        HTTP timeout in seconds for JSON-RPC calls (default 300).
    card_timeout : float
        HTTP timeout in seconds for agent card discovery (default 15).
    headers : dict, optional
        Extra headers sent with every JSON-RPC request (e.g. auth tokens).
    method : str, optional
        JSON-RPC method name (default ``message/send``).
        Override when an agent uses a non-standard method.
    request_signer : callable, optional
        Per-request signer ``(method, url, headers, body_bytes) -> headers`` for
        request-aware auth such as AWS SigV4 (Bedrock AgentCore). When set, the
        JSON-RPC body and agent-card discovery GET are signed.
    """

    def __init__(
        self,
        timeout: float = 620.0,
        card_timeout: float = 15.0,
        headers: Optional[Dict[str, str]] = None,
        method: str = DEFAULT_A2A_METHOD,
        request_signer: Optional[RequestSigner] = None,
    ):
        self.timeout = timeout
        self.card_timeout = card_timeout
        self.headers = headers
        self.method = method
        self.request_signer = request_signer

    async def discover(self, agent_base_url: str) -> Dict[str, Any]:
        """Layer 1 — Fetch and return the agent card."""
        return await fetch_agent_card(
            agent_base_url,
            timeout=self.card_timeout,
            request_signer=self.request_signer,
        )

    async def call_rpc(
        self,
        agent_base_url: str,
        method: str,
        params: Dict[str, Any],
    ) -> Any:
        """Layer 2 — Send a raw JSON-RPC call."""
        return await call_a2a_jsonrpc(
            agent_base_url,
            method,
            params,
            headers=self.headers,
            timeout=self.timeout,
            request_signer=self.request_signer,
        )

    async def send_message(
        self,
        agent_base_url: str,
        user_input: Optional[str] = None,
        *,
        data: Optional[Dict[str, Any]] = None,
        method: Optional[str] = None,
        message_id: Optional[str] = None,
        agent_card: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """Full 3-layer dispatch: discover → build params → send.

        This is the primary entry point.  It supports every A2A agent
        pattern because the caller decides what goes into the message:

        - **Text agents**: pass ``user_input="your prompt"``.
        - **Structured agents**: pass ``data={"prompt": "...", ...}``
          with whatever fields the agent expects.
        - **Mixed**: pass both ``user_input`` and ``data``.

        Parameters
        ----------
        agent_base_url : str
            Root URL of the A2A agent.
        user_input : str, optional
            Plain text prompt — produces a ``kind: text`` part.
        data : dict, optional
            Structured payload — produces a ``kind: data`` part.
            The dict contents are agent-specific (e.g. ``prompt``,
            ``file_base64``, ``session_id``, etc.).
        method : str, optional
            JSON-RPC method override for this call.
        message_id : str, optional
            Explicit message ID; auto-generated when omitted.
        agent_card : dict, optional
            Pre-fetched agent card.  When provided, Layer 1 discovery
            is skipped.

        Returns
        -------
        Any
            The ``result`` object from the JSON-RPC response.

        Raises
        ------
        A2ACardResolutionError
            If the agent card cannot be fetched.
        A2AJsonRpcError
            If the agent returns a JSON-RPC error.
        """
        # Layer 1 — Discovery (optional when card is pre-fetched)
        if not agent_card:
            agent_card = await self.discover(agent_base_url)

        # Layer 3 — Build params based on method type
        rpc_method = method or self.method

        if rpc_method == "tasks/send":
            # tasks/send uses: {"id": "<task_id>", "metadata": {"params": {...}}}
            params = build_task_params(
                user_input=user_input,
                data=data,
            )
            log_id = params["id"]
        else:
            # message/send uses: {"message": {"role": "user", "parts": [...]}}
            params = build_message_params(
                user_input=user_input,
                data=data,
                message_id=message_id,
            )
            log_id = params["message"]["messageId"]

        # Layer 2 — JSON-RPC dispatch
        result = await self.call_rpc(agent_base_url, rpc_method, params)

        logger.info(
            f"[A2A-CALLER] Message sent to {agent_base_url} "
            f"(method={rpc_method}, id={log_id})"
        )
        return result

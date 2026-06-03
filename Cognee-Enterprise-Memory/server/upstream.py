"""Direct HTTP client to upstream Cognee server.

Mirrors the auth + transport logic from Cognee-Service/app/services/cognee_client.py
but is intentionally smaller — only the methods this app needs:
    * add_files       — POST /api/v1/add (multipart)
    * cognify         — POST /api/v1/cognify
    * list_datasets   — GET  /api/v1/datasets
    * get_graph_json  — GET  /api/v1/visualize + parse embedded graph data
    * get_graph_html  — GET  /api/v1/visualize (raw HTML, iframe fallback)

NO SDK is used. Pure HTTP via httpx.
"""
from __future__ import annotations

import asyncio
import json
import logging
import random
import re
from typing import Any, Iterable

import httpx

from .config import settings

logger = logging.getLogger(__name__)

_TRANSIENT_STATUS = {408, 502, 503, 504}


class UpstreamError(RuntimeError):
    """Raised when the upstream returns a non-retryable error."""

    def __init__(self, status: int, detail: str):
        super().__init__(f"upstream HTTP {status}: {detail[:240]}")
        self.status = status
        self.detail = detail


class CogneeUpstream:
    """Single async HTTP client to upstream Cognee — one instance per process."""

    def __init__(self) -> None:
        limits = httpx.Limits(
            max_connections=settings.upstream_max_connections,
            max_keepalive_connections=settings.upstream_max_keepalive,
        )
        self._http = httpx.AsyncClient(
            base_url=settings.upstream_url,
            timeout=settings.upstream_timeout,
            limits=limits,
        )
        self._jwt: str | None = None
        self._jwt_lock = asyncio.Lock()

    async def close(self) -> None:
        await self._http.aclose()

    # ── Auth ──────────────────────────────────────────────────────────
    def _auth_headers(self) -> dict[str, str]:
        h: dict[str, str] = {}
        if self._jwt:
            h["Authorization"] = f"Bearer {self._jwt}"
        elif settings.upstream_static_token:
            h["Authorization"] = f"Bearer {settings.upstream_static_token}"
        return h

    async def _login(self) -> str | None:
        """POST form-encoded credentials to /auth/login; return JWT or None."""
        try:
            resp = await self._http.post(
                settings.upstream_login_path,
                data={
                    "username": settings.upstream_email,
                    "password": settings.upstream_password,
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
        except httpx.HTTPError as exc:
            logger.warning("upstream login transport error: %s", exc)
            return None
        if resp.status_code >= 400:
            logger.info(
                "upstream login HTTP %s — will try to register: %s",
                resp.status_code,
                resp.text[:200],
            )
            return None
        try:
            data = resp.json()
        except ValueError:
            return None
        return data.get("access_token") or data.get("token")

    async def _register(self) -> None:
        """Best-effort register; ignore 'user exists'."""
        try:
            await self._http.post(
                settings.upstream_register_path,
                json={
                    "email": settings.upstream_email,
                    "password": settings.upstream_password,
                    "is_active": True,
                    "is_superuser": False,
                    "is_verified": True,
                },
            )
        except httpx.HTTPError as exc:
            logger.warning("upstream register transport error: %s", exc)

    async def _ensure_jwt(self) -> None:
        if self._jwt or settings.upstream_static_token:
            return
        async with self._jwt_lock:
            if self._jwt:
                return
            token = await self._login()
            if not token:
                await self._register()
                token = await self._login()
            if not token:
                raise UpstreamError(401, "upstream login failed after register")
            self._jwt = token

    # ── Core request with retry + one-shot JWT refresh ────────────────
    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: Any | None = None,
        data: Any | None = None,
        files: Any | None = None,
        extra_headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        await self._ensure_jwt()
        attempt = 0
        last_exc: Exception | None = None
        refreshed = False
        while attempt <= settings.retry_attempts:
            headers = self._auth_headers()
            if extra_headers:
                headers.update(extra_headers)
            try:
                resp = await self._http.request(
                    method, path,
                    params=params, json=json_body, data=data, files=files,
                    headers=headers,
                )
            except httpx.HTTPError as exc:
                last_exc = exc
                logger.warning(
                    "upstream transport error attempt=%d %s %s -> %s: %s",
                    attempt, method, path, type(exc).__name__, exc or "(no detail)",
                )
            else:
                if resp.status_code == 401 and not refreshed:
                    # Token may have expired — drop & retry once
                    refreshed = True
                    self._jwt = None
                    await self._ensure_jwt()
                    continue
                if resp.status_code not in _TRANSIENT_STATUS:
                    return resp
                logger.info(
                    "upstream %s %s -> %d (transient) attempt=%d",
                    method, path, resp.status_code, attempt,
                )
            attempt += 1
            if attempt > settings.retry_attempts:
                break
            backoff = min(
                settings.retry_max_backoff_ms,
                settings.retry_backoff_base_ms * (2 ** (attempt - 1)),
            )
            await asyncio.sleep(backoff / 1000 + random.random() * 0.05)
        if last_exc:
            raise UpstreamError(502, f"transport: {last_exc}")
        return resp  # type: ignore[return-value]

    # ── Public API ────────────────────────────────────────────────────
    async def list_datasets(self) -> list[dict[str, Any]]:
        resp = await self._request("GET", settings.upstream_datasets_path)
        if resp.status_code >= 400:
            raise UpstreamError(resp.status_code, resp.text)
        try:
            payload = resp.json()
        except ValueError:
            return []
        if isinstance(payload, dict) and "datasets" in payload:
            payload = payload["datasets"]
        return [d for d in (payload or []) if isinstance(d, dict)]

    async def add_files(
        self, dataset_name: str, files: Iterable[tuple[str, bytes, str]]
    ) -> dict[str, Any]:
        """Upload one or more files to a dataset.

        files: iterable of (filename, content_bytes, content_type)
        """
        multipart = [
            (settings.add_file_field, (fn, content, ctype)) for fn, content, ctype in files
        ]
        if not multipart:
            raise UpstreamError(400, "no files provided")
        # Upstream /add expects the dataset name as a multipart form field,
        # not a query param — sending it as a query yields 400.
        resp = await self._request(
            "POST",
            settings.upstream_add_path,
            data={settings.add_dataset_param: dataset_name},
            files=multipart,
        )
        if resp.status_code >= 400:
            raise UpstreamError(resp.status_code, resp.text)
        try:
            return resp.json()
        except ValueError:
            return {"status": "ok", "raw": resp.text[:240]}

    async def cognify(self, dataset_name: str) -> dict[str, Any]:
        resp = await self._request(
            "POST",
            settings.upstream_cognify_path,
            json_body={settings.dataset_field: [dataset_name]},
        )
        if resp.status_code >= 400:
            raise UpstreamError(resp.status_code, resp.text)
        try:
            return resp.json()
        except ValueError:
            return {"status": "ok"}

    async def _resolve_dataset_id(self, name: str) -> str:
        for d in await self.list_datasets():
            if d.get("name") == name and d.get("id"):
                return str(d["id"])
        raise UpstreamError(404, f"dataset {name!r} not found upstream")

    async def delete_dataset(self, dataset_name: str) -> bool:
        """Delete dataset upstream (files, chunks, graph). Returns True if deleted,
        False if it didn't exist upstream (idempotent)."""
        try:
            dataset_id = await self._resolve_dataset_id(dataset_name)
        except UpstreamError as exc:
            if exc.status == 404:
                return False
            raise
        path = settings.upstream_delete_dataset_path.format(dataset_id=dataset_id)
        resp = await self._request("DELETE", path)
        if resp.status_code == 404:
            return False
        if resp.status_code >= 400:
            raise UpstreamError(resp.status_code, resp.text)
        return True

    async def get_graph_html(self, dataset_name: str) -> str:
        dataset_id = await self._resolve_dataset_id(dataset_name)
        resp = await self._request(
            "GET",
            settings.upstream_visualize_path,
            params={"dataset_id": dataset_id},
        )
        ctype = resp.headers.get("content-type", "") or ""
        if resp.status_code == 409 and "application/json" in ctype:
            try:
                err = resp.json()
            except ValueError:
                err = {"error": resp.text[:240]}
            raise UpstreamError(409, f"visualize error: {err}")
        if resp.status_code >= 400:
            raise UpstreamError(resp.status_code, resp.text)
        body = resp.text
        if not body.strip():
            raise UpstreamError(
                502, f"upstream returned empty visualisation for {dataset_name!r} — cognify first?"
            )
        return body

    async def get_graph_json(self, dataset_name: str) -> dict[str, Any]:
        """Fetch upstream visualize HTML and extract embedded graph data.

        Cognee's visualize page builds a self-contained HTML where the
        nodes + links are emitted as JSON-ish JS literals. We pull them
        out and return the canonical {subgraph: {nodes, edges}} shape
        the D3 UI consumes.
        """
        html = await self.get_graph_html(dataset_name)
        nodes, edges = _extract_graph(html)
        return {
            "subgraph": {"nodes": nodes, "edges": edges},
            "total_nodes_in_dataset": len(nodes),
            "total_edges_in_dataset": len(edges),
        }


# ── Graph extraction from upstream HTML ───────────────────────────────
# Cognee's visualize page typically embeds graph data as JavaScript
# assignments. We try multiple known patterns and return the first that
# parses. Patterns are ordered most-specific first.

_JSON_BLOCK = r"(\[\s*(?:\{[\s\S]*?\}\s*,?\s*)*\])"

_NODE_PATTERNS = [
    re.compile(r"\bvar\s+nodes\s*=\s*" + _JSON_BLOCK),
    re.compile(r"\blet\s+nodes\s*=\s*" + _JSON_BLOCK),
    re.compile(r"\bconst\s+nodes\s*=\s*" + _JSON_BLOCK),
    re.compile(r"\"nodes\"\s*:\s*" + _JSON_BLOCK),
]
_EDGE_PATTERNS = [
    re.compile(r"\bvar\s+(?:links|edges)\s*=\s*" + _JSON_BLOCK),
    re.compile(r"\blet\s+(?:links|edges)\s*=\s*" + _JSON_BLOCK),
    re.compile(r"\bconst\s+(?:links|edges)\s*=\s*" + _JSON_BLOCK),
    re.compile(r"\"(?:links|edges)\"\s*:\s*" + _JSON_BLOCK),
]


def _first_json_array(html: str, patterns: list[re.Pattern[str]]) -> list[dict[str, Any]]:
    for pat in patterns:
        m = pat.search(html)
        if not m:
            continue
        raw = m.group(1)
        # Normalize JS → JSON: single quotes, unquoted keys
        candidate = raw
        try:
            return _parse_jsonish(candidate)
        except ValueError:
            continue
    return []


def _parse_jsonish(raw: str) -> list[dict[str, Any]]:
    """Parse JSON, then fall back to lenient JS-object parse."""
    try:
        data = json.loads(raw)
    except ValueError:
        # Convert JS object literals to JSON: replace single quotes, quote keys
        fixed = re.sub(r"([\{,]\s*)([A-Za-z_][\w]*)\s*:", r'\1"\2":', raw)
        fixed = fixed.replace("'", '"')
        # Strip trailing commas
        fixed = re.sub(r",(\s*[\}\]])", r"\1", fixed)
        data = json.loads(fixed)
    if not isinstance(data, list):
        raise ValueError("expected array")
    return [d for d in data if isinstance(d, dict)]


def _normalize_node(raw: dict[str, Any]) -> dict[str, Any]:
    nid = raw.get("id") or raw.get("name") or raw.get("uuid")
    if nid is None:
        return {}
    label = raw.get("label") or raw.get("name") or raw.get("title") or str(nid)
    return {
        "id": str(nid),
        "label": str(label),
        "type": str(raw.get("type") or raw.get("group") or raw.get("category") or "Unknown"),
        "file_path": str(raw.get("file_path") or raw.get("source_file") or ""),
        "description": str(raw.get("description") or raw.get("summary") or ""),
        "role": "default",
    }


def _normalize_edge(raw: dict[str, Any]) -> dict[str, Any]:
    src = raw.get("source") or raw.get("from") or raw.get("src")
    tgt = raw.get("target") or raw.get("to") or raw.get("dst")
    if src is None or tgt is None:
        return {}
    # Some builds emit {source: {id: ...}} objects
    if isinstance(src, dict):
        src = src.get("id") or src.get("name")
    if isinstance(tgt, dict):
        tgt = tgt.get("id") or tgt.get("name")
    return {
        "source": str(src),
        "target": str(tgt),
        "type": str(raw.get("type") or raw.get("relationship_name") or raw.get("label") or "related"),
    }


def _extract_graph(html: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    raw_nodes = _first_json_array(html, _NODE_PATTERNS)
    raw_edges = _first_json_array(html, _EDGE_PATTERNS)
    nodes = [n for n in (_normalize_node(r) for r in raw_nodes) if n]
    edges = [e for e in (_normalize_edge(r) for r in raw_edges) if e]
    # Drop edges whose endpoints aren't in the node set
    node_ids = {n["id"] for n in nodes}
    edges = [e for e in edges if e["source"] in node_ids and e["target"] in node_ids]
    return nodes, edges


# ── Module-level singleton ────────────────────────────────────────────
_singleton: CogneeUpstream | None = None


def get_upstream() -> CogneeUpstream:
    global _singleton
    if _singleton is None:
        _singleton = CogneeUpstream()
    return _singleton


async def shutdown_upstream() -> None:
    global _singleton
    if _singleton is not None:
        await _singleton.close()
        _singleton = None

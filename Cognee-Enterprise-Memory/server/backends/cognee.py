"""Cognee adapter — direct HTTP to upstream Cognee server.

Implements :class:`MemoryBackend` against Cognee's
``/api/v1/{add, cognify, improve, datasets, visualize}`` HTTP API.
No SDK is used — pure httpx.
"""
from __future__ import annotations

import asyncio
import json
import logging
import random
import re
import socket
import time
from typing import Any, Iterable

import httpx

from .. import tracing
from ..config import settings
from . import BackendError, MemoryBackend

logger = logging.getLogger(__name__)

_TRANSIENT_STATUS = {408, 502, 503, 504}
# Marker prefix used by ``_request`` when a call fails at the transport layer
# (connection dropped/reset) rather than returning an HTTP status. Reconcile
# logic keys off this to distinguish "lost the connection" from a real error.
_TRANSPORT_ERROR_PREFIX = "transport:"


def _keepalive_socket_options() -> list[tuple[int, int, int]] | None:
    """Socket options that enable TCP keepalive on the EM->upstream connection.

    cognify/add keep one HTTP request open for minutes while upstream streams
    nothing back; without keepalive an idle gateway/LB or OS cutoff can reset
    the socket. ``SO_KEEPALIVE`` is portable; the finer ``TCP_KEEPIDLE/INTVL/
    CNT`` knobs are added only when the running platform exposes them.
    """
    if not settings.upstream_tcp_keepalive:
        return None
    opts: list[tuple[int, int, int]] = [(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)]
    if hasattr(socket, "TCP_KEEPIDLE"):
        opts.append((socket.IPPROTO_TCP, socket.TCP_KEEPIDLE, settings.upstream_tcp_keepalive_idle_s))
    if hasattr(socket, "TCP_KEEPINTVL"):
        opts.append((socket.IPPROTO_TCP, socket.TCP_KEEPINTVL, settings.upstream_tcp_keepalive_interval_s))
    if hasattr(socket, "TCP_KEEPCNT"):
        opts.append((socket.IPPROTO_TCP, socket.TCP_KEEPCNT, settings.upstream_tcp_keepalive_count))
    return opts


def _summarise_req(params, json_body, data, files) -> str:
    parts = []
    if params:    parts.append(f"params={params!r}")
    if json_body: parts.append(f"json={json.dumps(json_body)[:300]}")
    if data:      parts.append(f"data={data!r}"[:300])
    if files:
        names = []
        for entry in files:
            # httpx accepts: (field, (filename, content, ctype)) or (field, fileobj)
            try:
                _field, payload = entry
                if isinstance(payload, tuple):
                    names.append(str(payload[0]))
                else:
                    names.append(str(_field))
            except Exception:
                names.append(repr(entry)[:40])
        parts.append(f"files=[{', '.join(names)}]")
    return " ".join(parts) or "(no body)"


class CogneeBackend(MemoryBackend):
    """Single async HTTP client to upstream Cognee — one instance per process."""

    name = "cognee"

    def __init__(self) -> None:
        limits = httpx.Limits(
            max_connections=settings.upstream_max_connections,
            max_keepalive_connections=settings.upstream_max_keepalive,
        )
        # Custom transport so we can enable TCP keepalive on the socket — long
        # silent cognify waits otherwise risk an idle connection reset (~5 min).
        keepalive_opts = _keepalive_socket_options()
        transport = httpx.AsyncHTTPTransport(
            limits=limits,
            retries=0,
            socket_options=keepalive_opts,
        )
        self._http = httpx.AsyncClient(
            base_url=settings.upstream_url,
            timeout=settings.upstream_timeout,
            transport=transport,
        )
        self._jwt: str | None = None
        self._jwt_lock = asyncio.Lock()
        # Emit the resolved network/reconcile config once at startup. In the
        # cloud this is the fastest way to confirm keepalive is actually enabled
        # AND which fine-grained TCP_KEEP* knobs the running kernel exposed
        # (they silently no-op on platforms that lack them, e.g. local Windows).
        _fine = [
            name for name in ("TCP_KEEPIDLE", "TCP_KEEPINTVL", "TCP_KEEPCNT")
            if hasattr(socket, name)
        ]
        logger.info(
            "cognee backend HTTP client ready — upstream=%s default_timeout=%ss "
            "max_conn=%s max_keepalive=%s | tcp_keepalive=%s idle=%ss intvl=%ss cnt=%s "
            "socket_opts=%s fine_grained_available=%s | reconcile=%s timeout=%ss poll=%ss "
            "| cognify_request_timeout=%s heartbeat=%ss",
            settings.upstream_url, settings.upstream_timeout,
            settings.upstream_max_connections, settings.upstream_max_keepalive,
            settings.upstream_tcp_keepalive, settings.upstream_tcp_keepalive_idle_s,
            settings.upstream_tcp_keepalive_interval_s, settings.upstream_tcp_keepalive_count,
            keepalive_opts, (_fine or "none"),
            settings.cognify_reconcile_enabled, settings.cognify_reconcile_timeout_s,
            settings.cognify_reconcile_poll_interval_s,
            (f"{settings.cognify_request_timeout_s}s" if settings.cognify_request_timeout_s else "off (no timeout)"),
            settings.cognify_heartbeat_interval_s,
        )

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
                resp.status_code, resp.text[:200],
            )
            return None
        try:
            data = resp.json()
        except ValueError:
            return None
        return data.get("access_token") or data.get("token")

    async def _register(self) -> None:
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
                raise BackendError(401, "upstream login failed after register")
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
        timeout: float | None | object = ...,
        allow_transport_retry: bool = True,
    ) -> httpx.Response:
        await self._ensure_jwt()
        attempt = 0
        last_exc: Exception | None = None
        refreshed = False
        while attempt <= settings.retry_attempts:
            headers = self._auth_headers()
            if extra_headers:
                headers.update(extra_headers)
            t0 = time.perf_counter()
            req_kwargs: dict[str, Any] = dict(
                params=params, json=json_body, data=data, files=files, headers=headers,
            )
            if timeout is not ...:
                req_kwargs["timeout"] = timeout
            try:
                resp = await self._http.request(method, path, **req_kwargs)
            except httpx.HTTPError as exc:
                last_exc = exc
                dt = (time.perf_counter() - t0) * 1000
                tracing.record_upstream(
                    method=method,
                    url=f"{settings.upstream_url}{path}",
                    status=None,
                    duration_ms=dt,
                    request_summary=_summarise_req(params, json_body, data, files),
                    response_body=None,
                    response_ct=None,
                    error=f"{type(exc).__name__}: {exc or '(no detail)'}",
                )
                logger.warning(
                    "upstream transport error attempt=%d %s %s -> %s: %s",
                    attempt, method, path, type(exc).__name__, exc or "(no detail)",
                )
                # Non-idempotent long ops (cognify) must NOT be re-fired on a
                # dropped connection — re-running a heavy build is harmful. Bail
                # out immediately so the caller can reconcile instead.
                if not allow_transport_retry:
                    break
            else:
                dt = (time.perf_counter() - t0) * 1000
                tracing.record_upstream(
                    method=method,
                    url=f"{settings.upstream_url}{path}",
                    status=resp.status_code,
                    duration_ms=dt,
                    request_summary=_summarise_req(params, json_body, data, files),
                    response_body=resp.content,
                    response_ct=resp.headers.get("content-type"),
                )
                if resp.status_code == 401 and not refreshed:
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
            raise BackendError(502, f"{_TRANSPORT_ERROR_PREFIX} {last_exc}")
        return resp  # type: ignore[return-value]

    async def _request_with_heartbeat(
        self, dataset_name: str, label: str, **request_kwargs: Any
    ) -> httpx.Response:
        """Run a long, silent upstream request (cognify) while logging progress.

        Upstream streams nothing until the whole build finishes, so a healthy
        multi-minute run and a hung/dropped connection look identical from EM —
        both are just silence. Here we launch the request as a task and, every
        ``cognify_heartbeat_interval_s`` seconds, log elapsed time plus the LIVE
        upstream node/edge counts. That makes the cloud logs answer the two
        questions we actually care about: "is EM still waiting?" and "is upstream
        still building or has it gone quiet?". Purely observational — the request
        itself is untouched and its result/exception propagates unchanged.
        """
        interval = settings.cognify_heartbeat_interval_s
        task: asyncio.Task[httpx.Response] = asyncio.ensure_future(
            self._request(**request_kwargs)
        )
        if interval <= 0:
            return await task
        start = time.monotonic()
        beat = 0
        try:
            while True:
                done, _ = await asyncio.wait({task}, timeout=interval)
                if done:
                    return task.result()
                beat += 1
                elapsed = time.monotonic() - start
                counts = await self._graph_counts(dataset_name)
                logger.info(
                    "%s %s heartbeat#%d: still awaiting upstream response — "
                    "elapsed=%.0fs upstream_graph=%s (keepalive=%s, hard_timeout=%s)",
                    label, dataset_name, beat, elapsed,
                    (f"{counts[0]} nodes/{counts[1]} edges" if counts else "unavailable"),
                    settings.upstream_tcp_keepalive,
                    (f"{settings.cognify_request_timeout_s}s"
                     if settings.cognify_request_timeout_s else "off"),
                )
        except asyncio.CancelledError:
            task.cancel()
            raise

    # ── MemoryBackend impl ───────────────────────────────────────────
    async def list_datasets(self) -> list[dict[str, Any]]:
        resp = await self._request("GET", settings.upstream_datasets_path)
        if resp.status_code >= 400:
            raise BackendError(resp.status_code, resp.text)
        try:
            payload = resp.json()
        except ValueError:
            return []
        if isinstance(payload, dict) and "datasets" in payload:
            payload = payload["datasets"]
        return [d for d in (payload or []) if isinstance(d, dict)]

    async def add_files(
        self,
        dataset_name: str,
        files: Iterable[tuple[str, bytes, str]],
        node_set: list[str] | None = None,
    ) -> dict[str, Any]:
        multipart = [
            (settings.add_file_field, (fn, content, ctype)) for fn, content, ctype in files
        ]
        if not multipart:
            raise BackendError(400, "no files provided")
        # When app_id (node_set) is supplied, tag every node from this batch so
        # multiple apps can share one dataset and be scoped at search time. A
        # list value sends repeated form fields, matching upstream's
        # ``node_set: Optional[List[str]] = Form(...)``.
        form_data: dict[str, Any] = {settings.add_dataset_param: dataset_name}
        if node_set:
            form_data[settings.add_node_set_field] = list(node_set)
        # Heavy op: the Docling loader can spend minutes converting/OCR-ing a
        # PDF (+ embedding + remote/cloud Milvus writes) before upstream
        # responds — far longer than the short default upstream_timeout, which
        # caused ReadTimeout mid-ingest and a wasteful retry. Disable the
        # per-call timeout to match cognify/search/code_* (all timeout=None).
        resp = await self._request(
            "POST",
            settings.upstream_add_path,
            data=form_data,
            files=multipart,
            timeout=None,
        )
        if resp.status_code >= 400:
            raise BackendError(resp.status_code, resp.text)
        try:
            return resp.json()
        except ValueError:
            return {"status": "ok", "raw": resp.text[:240]}

    # ── Cognify drop reconciliation ──────────────────────────────────
    async def _graph_counts(self, dataset_name: str) -> tuple[int, int] | None:
        """(node_count, edge_count) for a dataset's graph, or None if unavailable."""
        try:
            data = await self.get_graph_json(dataset_name)
        except Exception as exc:  # noqa: BLE001 — advisory signal only
            logger.debug("reconcile: graph counts unavailable for %s: %s", dataset_name, exc)
            return None
        return (
            int(data.get("total_nodes_in_dataset") or 0),
            int(data.get("total_edges_in_dataset") or 0),
        )

    @staticmethod
    def _is_transport_drop(exc: BackendError) -> bool:
        return exc.status == 502 and str(exc.detail).startswith(_TRANSPORT_ERROR_PREFIX)

    async def _await_cognify_completion(
        self, dataset_name: str, baseline: tuple[int, int] | None
    ) -> bool:
        """Poll the upstream graph until a dropped cognify has clearly finished.

        Upstream keeps building after EM loses the connection. We watch the
        dataset's node+edge total: once it has grown past the pre-cognify
        baseline AND stops changing between two consecutive polls, the build has
        settled and we treat the run as complete. Returns False if the reconcile
        window elapses without a confirmed, settled growth.
        """
        base_total = (baseline[0] + baseline[1]) if baseline else 0
        interval = max(2, settings.cognify_reconcile_poll_interval_s)
        deadline = time.monotonic() + max(interval, settings.cognify_reconcile_timeout_s)
        start = time.monotonic()
        prev_total: int | None = None
        poll = 0
        while time.monotonic() < deadline:
            await asyncio.sleep(interval)
            poll += 1
            counts = await self._graph_counts(dataset_name)
            elapsed = time.monotonic() - start
            if counts is None:
                logger.info(
                    "reconcile %s: poll#%d (elapsed=%.0fs) — graph counts unavailable, retrying",
                    dataset_name, poll, elapsed,
                )
                continue
            total = counts[0] + counts[1]
            logger.info(
                "reconcile %s: poll#%d (elapsed=%.0fs) — upstream_graph=%d nodes+edges "
                "(baseline=%d, prev=%s)",
                dataset_name, poll, elapsed, total, base_total, prev_total,
            )
            if total > base_total and prev_total is not None and total == prev_total:
                logger.info(
                    "reconcile: %s graph settled at %d nodes+edges (baseline %d) after %.0fs — "
                    "treating dropped cognify as complete",
                    dataset_name, total, base_total, elapsed,
                )
                return True
            prev_total = total
        logger.warning(
            "reconcile: %s NOT confirmed complete within %ds (baseline=%d, last=%s) — "
            "upstream may still be building or the graph never grew (incremental no-op?)",
            dataset_name, settings.cognify_reconcile_timeout_s, base_total, prev_total,
        )
        return False

    async def _maybe_reconcile_cognify(
        self, dataset_name: str, exc: BackendError, baseline: tuple[int, int] | None
    ) -> dict[str, Any] | None:
        """Handle a cognify BackendError: reconcile on a transport drop.

        Returns a synthetic success dict when upstream is confirmed to have
        finished despite the dropped connection; returns ``None`` when the error
        is not a reconcilable transport drop (caller should re-raise the
        original); raises ``504`` when the reconcile window elapses unconfirmed.
        """
        if not settings.cognify_reconcile_enabled:
            logger.info(
                "cognify %s failed (%s: %s) — reconcile disabled, propagating error",
                dataset_name, exc.status, str(exc.detail)[:200],
            )
            return None
        if not self._is_transport_drop(exc):
            logger.info(
                "cognify %s failed with a real upstream error (HTTP %s: %s) — not a "
                "transport drop, propagating instead of reconciling",
                dataset_name, exc.status, str(exc.detail)[:200],
            )
            return None
        logger.warning(
            "cognify connection to upstream dropped for %s (%s) — upstream may still "
            "be building; reconciling via graph stats (baseline=%s, window=%ss, poll=%ss) "
            "instead of failing/retrying",
            dataset_name, exc.detail, baseline,
            settings.cognify_reconcile_timeout_s, settings.cognify_reconcile_poll_interval_s,
        )
        if await self._await_cognify_completion(dataset_name, baseline):
            return {"status": "ok", "dataset": dataset_name, "reconciled": True}
        raise BackendError(
            504,
            f"cognify connection dropped and completion not confirmed within "
            f"{settings.cognify_reconcile_timeout_s}s for {dataset_name}",
        )

    async def cognify(self, dataset_name: str, *, incremental: bool = True) -> dict[str, Any]:
        body: dict[str, Any] = {settings.dataset_field: [dataset_name]}
        # Cognee processes only new/changed documents when incremental_loading is
        # on (its own default), skipping files already marked COMPLETED for this
        # dataset+pipeline. Sent explicitly so the flag is caller-controlled.
        body["incremental_loading"] = incremental
        baseline = await self._graph_counts(dataset_name) if settings.cognify_reconcile_enabled else None
        logger.info(
            "cognify %s: dispatching to upstream (incremental=%s, baseline=%s, timeout=%s)",
            dataset_name, incremental, baseline,
            (f"{settings.cognify_request_timeout_s}s" if settings.cognify_request_timeout_s else "none"),
        )
        try:
            resp = await self._request_with_heartbeat(
                dataset_name,
                "cognify",
                method="POST",
                path=settings.upstream_cognify_path,
                json_body=body,
                timeout=(settings.cognify_request_timeout_s or None),
                allow_transport_retry=False,
            )
        except BackendError as exc:
            reconciled = await self._maybe_reconcile_cognify(dataset_name, exc, baseline)
            if reconciled is not None:
                return reconciled
            raise
        if resp.status_code >= 400:
            raise BackendError(resp.status_code, resp.text)
        try:
            return resp.json()
        except ValueError:
            return {"status": "ok"}

    async def cognify_routed(
        self,
        dataset_name: str,
        store_types: dict[str, str],
        *,
        default_store_type: str = "vector_graph",
        ontology: tuple[bytes, str | None] | None = None,
        custom_prompt: str | None = None,
        incremental: bool = True,
    ) -> dict[str, Any]:
        """Build the graph with per-document routing via the upstream wrapper.

        Sends the ``{filename: store_type}`` map (+ optional ontology) to the
        upstream ``/api/v1/cognify/routed`` endpoint, which runs a reduced
        pipeline (no graph extraction) for ``vector`` documents and the full
        pipeline for ``vector_graph`` documents. If the wrapper is missing on an
        older upstream (404), transparently fall back to the plain cognify.

        ``incremental`` (default True) is forwarded as ``incremental_loading`` so
        upstream Cognee reprocesses only new/changed documents.
        """
        import base64

        body: dict[str, Any] = {
            "dataset_name": dataset_name,
            "store_types": store_types or {},
            "default_store_type": default_store_type,
            "incremental_loading": incremental,
        }
        if custom_prompt:
            body["custom_prompt"] = custom_prompt
        if ontology is not None:
            body["ontology_b64"] = base64.b64encode(ontology[0]).decode("ascii")
            body["ontology_format"] = ontology[1]
        baseline = await self._graph_counts(dataset_name) if settings.cognify_reconcile_enabled else None
        logger.info(
            "cognify_routed %s: dispatching to upstream (incremental=%s, baseline=%s, timeout=%s)",
            dataset_name, incremental, baseline,
            (f"{settings.cognify_request_timeout_s}s" if settings.cognify_request_timeout_s else "none"),
        )
        try:
            resp = await self._request_with_heartbeat(
                dataset_name,
                "cognify_routed",
                method="POST",
                path=settings.upstream_cognify_routed_path,
                json_body=body,
                timeout=(settings.cognify_request_timeout_s or None),
                allow_transport_retry=False,
            )
        except BackendError as exc:
            reconciled = await self._maybe_reconcile_cognify(dataset_name, exc, baseline)
            if reconciled is not None:
                return reconciled
            raise
        if resp.status_code == 404:
            logger.info(
                "upstream %s missing (404) — falling back to plain cognify for %s",
                settings.upstream_cognify_routed_path, dataset_name,
            )
            return await self.cognify(dataset_name, incremental=incremental)
        if resp.status_code >= 400:
            raise BackendError(resp.status_code, resp.text)
        try:
            return resp.json()
        except ValueError:
            return {"status": "ok"}

    async def sample_dataset_texts(
        self, dataset_name: str, k: int
    ) -> list[tuple[str, bytes]]:
        """Fetch raw bytes for a random sample of the dataset's documents.

        Calls the upstream ``/api/v1/datasets/sample_text`` wrapper. Returns
        ``[(filename, content_bytes), ...]``. If the wrapper is missing on an
        older upstream (404) or the call fails, returns ``[]`` so the caller
        falls back to the default store_type.
        """
        import base64

        if k <= 0:
            return []
        try:
            resp = await self._request(
                "POST",
                settings.upstream_dataset_sample_path,
                json_body={"dataset_name": dataset_name, "k": int(k)},
                timeout=None,
            )
        except Exception as exc:  # noqa: BLE001 — sampling is best-effort
            logger.warning("dataset sample call failed for %s: %s", dataset_name, exc)
            return []
        if resp.status_code == 404:
            logger.info(
                "upstream %s missing (404) — dataset-mode cognify for %s will use "
                "the default store_type",
                settings.upstream_dataset_sample_path, dataset_name,
            )
            return []
        if resp.status_code >= 400:
            logger.warning(
                "dataset sample HTTP %s for %s: %s",
                resp.status_code, dataset_name, resp.text[:200],
            )
            return []
        try:
            body = resp.json()
        except ValueError:
            return []
        out: list[tuple[str, bytes]] = []
        for doc in body.get("documents", []) or []:
            name = doc.get("name") or "document"
            b64 = doc.get("content_b64")
            if not b64:
                continue
            try:
                out.append((name, base64.b64decode(b64)))
            except (ValueError, TypeError):
                continue
        return out

    async def add_data_points(
        self,
        dataset_name: str,
        nodes: list[dict[str, Any]],
        edges: list[dict[str, Any]],
        *,
        run_summaries: bool = False,
    ) -> dict[str, Any]:
        """Proxy a structural code graph to the upstream wrapper endpoint.

        The upstream ``/api/v1/code/datapoints`` route (mounted by
        run_upstream_cognee.py) rebuilds typed cognee DataPoints from this
        JSON and calls ``add_data_points`` server-side. Long-running, so
        the per-call timeout is disabled (mirrors ``cognify``).
        """
        resp = await self._request(
            "POST",
            settings.upstream_code_datapoints_path,
            json_body={
                "dataset_name": dataset_name,
                "nodes": nodes,
                "edges": edges,
                "run_summaries": run_summaries,
                "write_batch_size": settings.code_write_batch_size,
            },
            timeout=None,
        )
        if resp.status_code >= 400:
            raise BackendError(resp.status_code, resp.text)
        try:
            return resp.json()
        except ValueError:
            return {"status": "ok"}

    async def code_impact(
        self,
        dataset_name: str,
        target: dict[str, Any],
        depth: int = 3,
        max_nodes: int = 50,
    ) -> dict[str, Any]:
        """Proxy a reverse-edge impact query to the upstream wrapper.

        The upstream ``/api/v1/code/impact`` route resolves seeds, walks
        the code graph in reverse, and returns the subgraph inline. Fast
        (graph-only) but uses the default timeout for headroom.
        """
        resp = await self._request(
            "POST",
            settings.upstream_code_impact_path,
            json_body={
                "dataset_name": dataset_name,
                "target": target,
                "depth": depth,
                "max_nodes": max_nodes,
            },
            timeout=None,
        )
        if resp.status_code >= 400:
            raise BackendError(resp.status_code, resp.text)
        try:
            return resp.json()
        except ValueError:
            return {"dataset_name": dataset_name}

    async def code_fix_plan(
        self,
        dataset_name: str,
        target: dict[str, Any] | None,
        intent: str,
        depth: int = 3,
        max_nodes: int = 50,
    ) -> dict[str, Any]:
        """Proxy a fix-plan request to the upstream wrapper.

        The upstream ``/api/v1/code/fix-plan`` route runs impact analysis
        then one LLM call (via cognee's LLMGateway), so the per-call
        timeout is disabled.
        """
        resp = await self._request(
            "POST",
            settings.upstream_code_fix_plan_path,
            json_body={
                "dataset_name": dataset_name,
                "target": target,
                "intent": intent,
                "depth": depth,
                "max_nodes": max_nodes,
            },
            timeout=None,
        )
        if resp.status_code >= 400:
            raise BackendError(resp.status_code, resp.text)
        try:
            return resp.json()
        except ValueError:
            return {"dataset_name": dataset_name, "intent": intent}

    async def search(
        self,
        dataset_name: str,
        query: str,
        query_type: str = "GRAPH_COMPLETION",
        top_k: int = 10,
        node_name: list[str] | None = None,
        session_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """Forward to upstream ``/search`` and normalise to chunk dicts.

        Long-running for completion modes (the upstream composes an
        answer via the LLM), so the per-call timeout is disabled. When
        ``node_name`` is given (an app's NodeSet/app_id) results are scoped to
        that set; omitting it searches the whole dataset. When ``session_id``
        is given it is forwarded to the upstream so cognee threads it into
        ``cognee.search`` for conversational/short-term memory (requires
        upstream caching + a session-aware completion type).
        """
        body = {
            "query": query,
            "search_type": query_type,
            settings.dataset_field: [dataset_name],
            "top_k": top_k,
        }
        if node_name:
            body[settings.search_node_name_field] = list(node_name)
        if session_id:
            body[settings.search_session_id_field] = session_id
        resp = await self._request(
            "POST",
            settings.upstream_search_path,
            json_body=body,
            timeout=None,
        )
        if resp.status_code >= 400:
            raise BackendError(resp.status_code, resp.text)
        try:
            payload = resp.json()
        except ValueError:
            payload = {"value": resp.text}
        return _coerce_chunks(payload)

    async def improve(self, dataset_name: str) -> dict[str, Any]:
        # NOTE: /improve has a DIFFERENT schema from /cognify — it wants the
        # singular ``dataset_name`` (or ``dataset_id``), not ``datasets: [..]``.
        resp = await self._request(
            "POST",
            settings.upstream_improve_path,
            json_body={"dataset_name": dataset_name},
            timeout=None,
        )
        if resp.status_code >= 400:
            raise BackendError(resp.status_code, resp.text)
        try:
            return resp.json()
        except ValueError:
            return {"status": "ok"}

    async def _resolve_dataset_id(self, name: str) -> str:
        for d in await self.list_datasets():
            if d.get("name") == name and d.get("id"):
                return str(d["id"])
        raise BackendError(404, f"dataset {name!r} not found upstream")

    async def delete_dataset(self, dataset_name: str) -> bool:
        try:
            dataset_id = await self._resolve_dataset_id(dataset_name)
        except BackendError as exc:
            if exc.status == 404:
                return False
            raise
        path = settings.upstream_delete_dataset_path.format(dataset_id=dataset_id)
        resp = await self._request("DELETE", path)
        if resp.status_code == 404:
            return False
        if resp.status_code >= 400:
            raise BackendError(resp.status_code, resp.text)
        return True

    async def delete_file(self, dataset_name: str, filename: str) -> dict[str, Any]:
        """Delete ONE document's vectors + graph from a dataset (Cognee-native).

        Forwards to the upstream ``/api/v1/data/delete`` wrapper, which resolves
        the filename to its cognee ``data_id`` and calls ``delete_data(mode="soft")``
        so the document's chunks + owned/orphaned entities and edges are removed
        while shared entities are preserved. Returns the wrapper's JSON
        (``{status, dataset, filename, data_id, mode}``). If the wrapper is
        missing on an older upstream (404), returns ``{"status": "unsupported"}``.
        """
        resp = await self._request(
            "POST",
            settings.upstream_delete_data_path,
            json_body={"dataset_name": dataset_name, "filename": filename, "mode": "soft"},
            timeout=None,
        )
        if resp.status_code == 404:
            logger.info(
                "upstream %s missing (404) — per-file delete unsupported for %s",
                settings.upstream_delete_data_path, dataset_name,
            )
            return {"status": "unsupported", "dataset": dataset_name, "filename": filename}
        if resp.status_code >= 400:
            raise BackendError(resp.status_code, resp.text)
        try:
            return resp.json()
        except ValueError:
            return {"status": "deleted", "dataset": dataset_name, "filename": filename}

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
            raise BackendError(409, f"visualize error: {err}")
        if resp.status_code >= 400:
            raise BackendError(resp.status_code, resp.text)
        body = resp.text
        if not body.strip():
            raise BackendError(
                502, f"upstream returned empty visualisation for {dataset_name!r} — cognify first?"
            )
        return body

    async def get_chunk_duplicates(
        self,
        dataset_name: str,
        *,
        threshold: float = 0.92,
        min_chars: int = 0,
        limit: int = 2000,
    ) -> dict[str, Any]:
        """Proxy to the upstream ``/api/v1/chunks/duplicates`` wrapper.

        The wrapper embeds + clusters server-side and returns only the clusters
        (no vectors), so the payload is small. Re-embedding upstream can be slow
        for large datasets, so the per-call timeout is disabled. A 404 path
        (older upstream) surfaces as BackendError(404) → "unavailable".
        """
        resp = await self._request(
            "POST",
            settings.upstream_chunks_duplicates_path,
            json_body={
                "dataset_name": dataset_name,
                "threshold": threshold,
                "min_chars": min_chars,
                "limit": limit,
            },
            timeout=None,
        )
        if resp.status_code >= 400:
            raise BackendError(resp.status_code, resp.text)
        try:
            return resp.json()
        except ValueError:
            return {"dataset": dataset_name, "count": 0, "clusters": []}

    async def get_graph_json(self, dataset_name: str) -> dict[str, Any]:
        html = await self.get_graph_html(dataset_name)
        nodes, edges = _extract_graph(html)
        return {
            "subgraph": {"nodes": nodes, "edges": edges},
            "total_nodes_in_dataset": len(nodes),
            "total_edges_in_dataset": len(edges),
        }


# ── Graph extraction from upstream HTML ───────────────────────────────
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
        try:
            return _parse_jsonish(m.group(1))
        except ValueError:
            continue
    return []


def _parse_jsonish(raw: str) -> list[dict[str, Any]]:
    try:
        data = json.loads(raw)
    except ValueError:
        fixed = re.sub(r"([\{,]\s*)([A-Za-z_][\w]*)\s*:", r'\1"\2":', raw)
        fixed = fixed.replace("'", '"')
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
    if isinstance(src, dict):
        src = src.get("id") or src.get("name")
    if isinstance(tgt, dict):
        tgt = tgt.get("id") or tgt.get("name")
    return {
        "source": str(src),
        "target": str(tgt),
        "type": str(
            raw.get("type")
            or raw.get("relation")          # cognee visualize uses this key
            or raw.get("relationship_name")
            or raw.get("label")
            or "related"
        ),
    }


def _extract_graph(html: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    raw_nodes = _first_json_array(html, _NODE_PATTERNS)
    raw_edges = _first_json_array(html, _EDGE_PATTERNS)
    nodes = [n for n in (_normalize_node(r) for r in raw_nodes) if n]
    edges = [e for e in (_normalize_edge(r) for r in raw_edges) if e]
    node_ids = {n["id"] for n in nodes}
    edges = [e for e in edges if e["source"] in node_ids and e["target"] in node_ids]
    return nodes, edges


# ── Search response normalisation ─────────────────────────────────────
def _chunk(text: str, score: float = 0.0, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"text": text, "score": score, "metadata": metadata or {}}


def _coerce_chunks(payload: Any) -> list[dict[str, Any]]:
    """Best-effort map an upstream cognee ``/search`` response to chunks.

    Cognee's ``/api/v1/search`` returns different shapes per ``search_type``:

    - ``CHUNKS``            → ``[{"text": "...", "score": ..., ...}, ...]``
    - ``GRAPH_COMPLETION``  → ``["The answer ..."]`` (bare completion list)
    - Cognee 1.1            → ``[{"dataset_id", "dataset_name",
                                "search_result": [...]}]`` (per-dataset envelope)
    - Older builds          → ``{"result": "..."}`` / ``{"chunks": [...]}``

    Unknown shapes return an empty list (the router logs a preview).
    """
    out: list[dict[str, Any]] = []
    if payload is None:
        return out

    # Unwrap a bare (non-dict) upstream body that ``resp.json()`` decoded
    # but a caller wrapped as ``{"value": ...}``.
    if isinstance(payload, dict) and set(payload.keys()) == {"value"}:
        payload = payload["value"]

    if isinstance(payload, str):
        text = payload.strip()
        if text:
            out.append(_chunk(text, metadata={"shape": "str"}))
        return out

    if isinstance(payload, dict):
        for key in ("result", "answer"):
            if isinstance(payload.get(key), str) and payload[key].strip():
                out.append(_chunk(payload[key].strip(), metadata={"shape": f"dict.{key}"}))
                return out

    items: list[Any] = []
    if isinstance(payload, dict):
        for key in ("chunks", "results", "data", "items", "value"):
            value = payload.get(key)
            if isinstance(value, list):
                items = value
                break
    elif isinstance(payload, list):
        items = payload

    if not items:
        return out

    for raw in items:
        if isinstance(raw, str):
            text = raw.strip()
            if text:
                out.append(_chunk(text, metadata={"shape": "list.str"}))
            continue
        if not isinstance(raw, dict):
            continue

        # Cognee 1.1 per-dataset envelope: flatten ``search_result``.
        if "search_result" in raw:
            sr = raw.get("search_result")
            ds_meta = {
                "shape": "dataset_envelope",
                "dataset_id": raw.get("dataset_id"),
                "dataset_name": raw.get("dataset_name"),
                "dataset_tenant_id": raw.get("dataset_tenant_id"),
            }
            sr_iter = [sr] if isinstance(sr, str) else (sr if isinstance(sr, list) else [])
            for entry in sr_iter:
                if isinstance(entry, str):
                    if entry.strip():
                        out.append(_chunk(entry.strip(), metadata=dict(ds_meta)))
                elif isinstance(entry, dict):
                    entry_text = (
                        entry.get("text")
                        or entry.get("content")
                        or entry.get("chunk_text")
                        or ""
                    )
                    if isinstance(entry_text, str) and entry_text.strip():
                        md = dict(ds_meta)
                        md.update(
                            {k: v for k, v in entry.items()
                             if k not in {"text", "content", "chunk_text"}}
                        )
                        out.append(_chunk(entry_text.strip(), _to_float(entry), md))
            continue

        text = (
            raw.get("text")
            or raw.get("content")
            or raw.get("chunk_text")
            or raw.get("answer")
            or raw.get("completion")
            or ""
        )
        if not isinstance(text, str) or not text.strip():
            continue
        metadata = {
            k: v for k, v in raw.items()
            if k not in {"text", "content", "chunk_text", "answer", "completion",
                         "score", "similarity", "similarity_score"}
        }
        out.append(_chunk(text.strip(), _to_float(raw), metadata))
    return out


def _to_float(raw: dict[str, Any]) -> float:
    val = raw.get("score") or raw.get("similarity") or raw.get("similarity_score") or 0.0
    try:
        return float(val)
    except (TypeError, ValueError):
        return 0.0

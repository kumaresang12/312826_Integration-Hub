"""Unit tests for the Ask AI service (EM parsing, SSE events, prompt, streaming)."""

import json
import sys
from pathlib import Path

import pytest

# Ask AI uses "from askai_service...", "from auth...", "from utils..." imports,
# which require src/ and src/reinvention_ai_integration_hub on sys.path.
_REPO_ROOT = Path(__file__).resolve().parents[1]
_SRC = _REPO_ROOT / "src"
_INNER_SRC = _SRC / "reinvention_ai_integration_hub"
for _p in (_SRC, _INNER_SRC):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from askai_service.models.askai import AskAiRequest  # noqa: E402
from askai_service.services.askai_service import AskAiService, _parse_delta  # noqa: E402
from askai_service.services.em_search_client import (  # noqa: E402
    AskAiRetrieval,
    EnterpriseMemorySearchClient,
    _extract_text,
)
from askai_service.services.query_router import (  # noqa: E402
    QueryRouteDecision,
    QueryRouter,
)
from askai_service.util import sse_events  # noqa: E402


# ---------------------------------------------------------------------------
# Request model validation
# ---------------------------------------------------------------------------


def test_request_requires_fields():
    with pytest.raises(Exception):
        AskAiRequest(query="hi", collection_id="c1")  # missing conversation_id


def test_request_rejects_blank_required():
    with pytest.raises(Exception):
        AskAiRequest(query="  ", collection_id="c1", conversation_id="conv1")


def test_request_optional_metadata_id():
    req = AskAiRequest(query="hi", collection_id="c1", conversation_id="conv1")
    assert req.metadata_id is None
    req2 = AskAiRequest(
        query="hi", collection_id="c1", conversation_id="conv1", metadata_id="m1"
    )
    assert req2.metadata_id == "m1"


def test_request_collection_and_app_optional():
    # collection_id and app_id may be omitted entirely.
    req = AskAiRequest(query="hi", conversation_id="conv1")
    assert req.collection_id is None
    assert req.app_id is None


def test_request_blank_collection_and_app_become_none():
    req = AskAiRequest(
        query="hi", conversation_id="conv1", collection_id="   ", app_id=""
    )
    assert req.collection_id is None
    assert req.app_id is None


def test_request_app_id_preserved():
    req = AskAiRequest(
        query="hi", conversation_id="conv1", collection_id="c1", app_id="app:finance"
    )
    assert req.collection_id == "c1"
    assert req.app_id == "app:finance"


# ---------------------------------------------------------------------------
# EM response parsing — "results" array only, empty => no context
# ---------------------------------------------------------------------------


def test_extract_text_variants():
    assert _extract_text("hello") == "hello"
    assert _extract_text({"text": "a"}) == "a"
    assert _extract_text({"content": "b"}) == "b"
    assert _extract_text({"payload": {"text": "nested"}}) == "nested"
    assert _extract_text({"irrelevant": 1}) is None
    assert _extract_text("   ") is None


def test_parse_results_present():
    payload = {"results": [{"text": "chunk one"}, {"content": "chunk two"}, "chunk three"]}
    result = EnterpriseMemorySearchClient._parse(payload)
    assert result.has_context is True
    assert result.chunk_count == 3
    assert result.chunks == ["chunk one", "chunk two", "chunk three"]


def test_parse_results_empty():
    result = EnterpriseMemorySearchClient._parse({"results": []})
    assert result.has_context is False
    assert result.chunk_count == 0


def test_parse_results_missing():
    result = EnterpriseMemorySearchClient._parse({"graph_completion": "ignored"})
    assert result.has_context is False


def test_parse_non_dict():
    result = EnterpriseMemorySearchClient._parse(["not", "a", "dict"])
    assert result.has_context is False


# ---------------------------------------------------------------------------
# SSE events
# ---------------------------------------------------------------------------


def _event_payload(frame: str) -> dict:
    assert frame.startswith("data: ")
    assert frame.endswith("\n\n")
    return json.loads(frame[len("data: ") : -2])


def test_source_event_sufficient():
    payload = _event_payload(
        sse_events.source_event(
            context_sufficient=True, chunk_count=3, conversation_id="c", collection_id="col"
        )
    )
    assert payload["eventName"] == "journey_source"
    assert payload["eventSource"] == sse_events.SOURCE_ASKAI
    assert payload["data"]["context_sufficient"] is True
    assert payload["data"]["chunk_count"] == 3


def test_source_event_fallback():
    payload = _event_payload(
        sse_events.source_event(context_sufficient=False, chunk_count=0)
    )
    assert payload["eventSource"] == sse_events.SOURCE_LLM_FALLBACK
    assert payload["data"]["context_sufficient"] is False


def test_response_format_event_defaults_md():
    payload = _event_payload(sse_events.response_format_event())
    assert payload["eventName"] == "askai_response"
    assert payload["data"]["format"] == "md"


def test_response_format_event_invalid_falls_back_to_md():
    payload = _event_payload(sse_events.response_format_event("pdf"))
    assert payload["data"]["format"] == "md"


def test_done_event():
    assert sse_events.done_event() == "data: [DONE]\n\n"


# ---------------------------------------------------------------------------
# LLM delta parsing
# ---------------------------------------------------------------------------


def test_parse_delta_content():
    line = 'data: {"choices":[{"delta":{"content":"Hello"}}]}'
    assert _parse_delta(line) == "Hello"


def test_parse_delta_done():
    assert _parse_delta("data: [DONE]") is None


def test_parse_delta_no_content():
    assert _parse_delta('data: {"choices":[{"delta":{}}]}') is None


def test_parse_delta_garbage():
    assert _parse_delta("not-sse") is None


# ---------------------------------------------------------------------------
# Prompt building
# ---------------------------------------------------------------------------


def test_build_system_prompt_without_context():
    svc = AskAiService(em_client=object())  # em_client unused for this path
    prompt = svc._build_system_prompt(AskAiRetrieval())
    # No retrieved chunks are injected when there is no context.
    assert "--- Chunk 1 ---" not in prompt


def test_build_system_prompt_with_context():
    svc = AskAiService(em_client=object())
    prompt = svc._build_system_prompt(AskAiRetrieval(chunks=["alpha", "beta"]))
    assert "--- Chunk 1 ---" in prompt
    assert "alpha" in prompt and "beta" in prompt


# ---------------------------------------------------------------------------
# End-to-end streaming (mocked EM + LLM)
# ---------------------------------------------------------------------------


class _FakeEmClient:
    def __init__(self, retrieval: AskAiRetrieval):
        self._retrieval = retrieval
        self.calls: list[dict] = []

    async def search(self, **kwargs):
        self.calls.append(kwargs)
        return self._retrieval


class _FakeRouter:
    """Router double that echoes caller values (or a preset decision)."""

    def __init__(self, decision=None):
        self._decision = decision

    async def resolve(self, *, query, tenant_id, collection_id=None, app_id=None, **_kw):
        if self._decision is not None:
            return self._decision
        return QueryRouteDecision(collection_id, app_id, "caller")

    def invalidate(self) -> int:
        return 0


@pytest.mark.asyncio
async def test_stream_answer_emits_events_in_order(monkeypatch):
    svc = AskAiService(
        em_client=_FakeEmClient(AskAiRetrieval(chunks=["ctx"])),
        query_router=_FakeRouter(),
    )

    async def _fake_stream(_messages, _tenant_config):
        yield sse_events.content_event("Hello")
        yield sse_events.content_event(" world")

    monkeypatch.setattr(svc, "_stream_llm", _fake_stream)

    req = AskAiRequest(query="q", collection_id="c1", conversation_id="conv1")
    frames = [f async for f in svc.stream_answer(req, tenant_id="t1")]

    payloads = [_event_payload(f) for f in frames if f != "data: [DONE]\n\n"]
    assert payloads[0]["eventName"] == "journey_source"
    assert payloads[0]["eventSource"] == sse_events.SOURCE_ASKAI
    assert payloads[1]["eventName"] == "askai_response"
    assert payloads[1]["data"]["format"] == "md"
    assert payloads[2] == {"type": "content", "content": "Hello"}
    assert payloads[3] == {"type": "content", "content": " world"}
    assert frames[-1] == "data: [DONE]\n\n"


@pytest.mark.asyncio
async def test_stream_answer_fallback_when_no_context(monkeypatch):
    svc = AskAiService(
        em_client=_FakeEmClient(AskAiRetrieval()),
        query_router=_FakeRouter(),
    )

    async def _fake_stream(_messages, _tenant_config):
        yield sse_events.content_event("fallback")

    monkeypatch.setattr(svc, "_stream_llm", _fake_stream)

    req = AskAiRequest(query="q", collection_id="c1", conversation_id="conv1")
    frames = [f async for f in svc.stream_answer(req, tenant_id="t1")]

    source = _event_payload(frames[0])
    assert source["eventSource"] == sse_events.SOURCE_LLM_FALLBACK
    assert source["data"]["context_sufficient"] is False


@pytest.mark.asyncio
async def test_stream_answer_skips_em_when_no_collection(monkeypatch):
    """When the router cannot resolve a collection, EM search is skipped."""
    em = _FakeEmClient(AskAiRetrieval(chunks=["should-not-be-used"]))
    svc = AskAiService(
        em_client=em,
        query_router=_FakeRouter(QueryRouteDecision(None, None, "none")),
    )

    async def _fake_stream(_messages, _tenant_config):
        yield sse_events.content_event("llm-only")

    monkeypatch.setattr(svc, "_stream_llm", _fake_stream)

    req = AskAiRequest(query="q", conversation_id="conv1")
    frames = [f async for f in svc.stream_answer(req, tenant_id="t1")]

    assert em.calls == []  # EM was never called
    source = _event_payload(frames[0])
    assert source["eventSource"] == sse_events.SOURCE_LLM_FALLBACK
    assert source["data"]["collection_id"] is None
    assert source["data"]["app_id"] is None


@pytest.mark.asyncio
async def test_stream_answer_uses_resolved_route(monkeypatch):
    """Resolved collection/app_id are forwarded to EM search and the SSE event."""
    em = _FakeEmClient(AskAiRetrieval(chunks=["ctx"]))
    svc = AskAiService(
        em_client=em,
        query_router=_FakeRouter(QueryRouteDecision("EM-DS-1", "app:finance", "llm")),
    )

    async def _fake_stream(_messages, _tenant_config):
        yield sse_events.content_event("ok")

    monkeypatch.setattr(svc, "_stream_llm", _fake_stream)

    req = AskAiRequest(query="q", conversation_id="conv1")
    frames = [f async for f in svc.stream_answer(req, tenant_id="t1")]

    assert em.calls[0]["collection_id"] == "EM-DS-1"
    assert em.calls[0]["app_id"] == "app:finance"
    source = _event_payload(frames[0])
    assert source["data"]["collection_id"] == "EM-DS-1"
    assert source["data"]["app_id"] == "app:finance"


# ---------------------------------------------------------------------------
# QueryRouter resolution (cache disabled — LLM/catalog paths mocked)
# ---------------------------------------------------------------------------

from askai_service.services.em_catalog_client import EmCollection  # noqa: E402


class _FakeCatalog:
    def __init__(self, collections=None):
        self._collections = collections or []
        self.collection_calls = 0

    async def list_collections(self, *_a, **_k):
        self.collection_calls += 1
        return self._collections


class _StubCollectionCache:
    """Collection-cache double: preset catalog for hits, records set/clear."""

    def __init__(self, cached=None):
        self._cached = cached
        self.set_calls: list[tuple] = []
        self.clear_calls = 0

    def get(self, _tenant_id):
        return self._cached

    def set(self, tenant_id, collections):
        self.set_calls.append((tenant_id, collections))

    def clear(self) -> int:
        self.clear_calls += 1
        return 0


def _router(catalog, llm_answers=None, collection_cache=None):
    """Build a QueryRouter with cache disabled and a fake catalog."""
    router = QueryRouter(
        catalog_client=catalog,
        router_config={"enabled": True},
        cache_config={"askai_query_cache": {"enabled": False}},
        collection_cache=collection_cache or _StubCollectionCache(),
    )
    answers = list(llm_answers or [])

    async def _fake_ask(_prompt, _tenant_id):
        return answers.pop(0) if answers else None

    router._ask_llm = _fake_ask  # type: ignore[assignment]
    return router


@pytest.mark.asyncio
async def test_router_fast_path_both_present():
    catalog = _FakeCatalog()
    router = _router(catalog)
    decision = await router.resolve(
        query="q", tenant_id="t1", collection_id="c1", app_id="app:finance"
    )
    assert decision.collection_id == "c1"
    assert decision.app_id == "app:finance"
    assert decision.source == "caller"
    # No catalog lookups needed on the fast path.
    assert catalog.collection_calls == 0


@pytest.mark.asyncio
async def test_router_caller_collection_resolves_app():
    catalog = _FakeCatalog(
        collections=[EmCollection(id="c1", name="Ops", app_ids=["finance", "legal"])]
    )
    router = _router(catalog, llm_answers=["finance"])
    decision = await router.resolve(query="q", tenant_id="t1", collection_id="c1")
    assert decision.collection_id == "c1"
    assert decision.app_id == "finance"
    assert catalog.collection_calls == 1


@pytest.mark.asyncio
async def test_router_full_resolution():
    catalog = _FakeCatalog(
        collections=[
            EmCollection(id="EM-1", name="Finance", app_ids=["finance", "tax"]),
            EmCollection(id="EM-2", name="Legal"),
        ],
    )
    router = _router(catalog, llm_answers=["EM-1", "finance"])
    decision = await router.resolve(query="q", tenant_id="t1")
    assert decision.collection_id == "EM-1"
    assert decision.app_id == "finance"
    assert decision.collection_name == "Finance"
    assert decision.source == "llm"


@pytest.mark.asyncio
async def test_router_single_collection_skips_llm():
    catalog = _FakeCatalog(collections=[EmCollection(id="EM-ONLY")])
    router = _router(catalog, llm_answers=[])
    decision = await router.resolve(query="q", tenant_id="t1")
    assert decision.collection_id == "EM-ONLY"
    assert decision.app_id is None


@pytest.mark.asyncio
async def test_router_single_app_skips_llm():
    catalog = _FakeCatalog(
        collections=[EmCollection(id="EM-ONLY", app_ids=["only-app"])]
    )
    router = _router(catalog, llm_answers=[])
    decision = await router.resolve(query="q", tenant_id="t1")
    assert decision.collection_id == "EM-ONLY"
    assert decision.app_id == "only-app"


@pytest.mark.asyncio
async def test_router_app_none_searches_whole_collection():
    catalog = _FakeCatalog(
        collections=[
            EmCollection(id="EM-1", app_ids=["finance", "legal"]),
            EmCollection(id="EM-2"),
        ],
    )
    router = _router(catalog, llm_answers=["EM-1", "NONE"])
    decision = await router.resolve(query="q", tenant_id="t1")
    assert decision.collection_id == "EM-1"
    assert decision.app_id is None


@pytest.mark.asyncio
async def test_router_no_collection_degrades_to_none():
    catalog = _FakeCatalog(collections=[])
    router = _router(catalog)
    decision = await router.resolve(query="q", tenant_id="t1")
    assert decision.collection_id is None
    assert decision.app_id is None
    assert decision.source == "none"


@pytest.mark.asyncio
async def test_router_never_raises_on_internal_error():
    catalog = _FakeCatalog(collections=[EmCollection(id="EM-1"), EmCollection(id="EM-2")])

    async def _boom(_prompt, _tenant_id):
        raise RuntimeError("llm down")

    router = _router(catalog)
    router._ask_llm = _boom  # type: ignore[assignment]
    decision = await router.resolve(query="q", tenant_id="t1")
    # Falls back gracefully rather than raising.
    assert decision.source == "none"


@pytest.mark.asyncio
async def test_router_collection_cache_hit_skips_api():
    """A cached catalog avoids the List Collections API call."""
    catalog = _FakeCatalog(collections=[EmCollection(id="SHOULD-NOT-BE-USED")])
    cache = _StubCollectionCache(
        cached=[EmCollection(id="EM-CACHED", name="Cached", app_ids=["a1"])]
    )
    router = _router(catalog, collection_cache=cache)
    decision = await router.resolve(query="q", tenant_id="t1")
    assert decision.collection_id == "EM-CACHED"
    assert decision.app_id == "a1"
    assert catalog.collection_calls == 0  # API skipped
    assert cache.set_calls == []  # nothing to hydrate on a hit


@pytest.mark.asyncio
async def test_router_collection_cache_miss_hydrates():
    """A cache miss fetches the API and hydrates the collection cache."""
    collections = [EmCollection(id="EM-1", name="Finance", app_ids=["finance"])]
    catalog = _FakeCatalog(collections=collections)
    cache = _StubCollectionCache(cached=None)
    router = _router(catalog, collection_cache=cache)
    decision = await router.resolve(query="q", tenant_id="t1")
    assert decision.collection_id == "EM-1"
    assert catalog.collection_calls == 1
    assert cache.set_calls == [("t1", collections)]


def test_router_invalidate_clears_collection_cache_when_query_cache_disabled():
    cache = _StubCollectionCache()
    router = QueryRouter(
        catalog_client=_FakeCatalog(),
        router_config={"enabled": True},
        cache_config={"askai_query_cache": {"enabled": False}},
        collection_cache=cache,
    )
    assert router.invalidate() == 0
    assert cache.clear_calls == 1


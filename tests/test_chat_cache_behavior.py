import os
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

# Mirror path setup used in existing tests.
_src = Path(__file__).resolve().parent.parent / "src"
_pkg = _src / "reinvention_ai_integration_hub"
for p in (_src, _pkg):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

os.environ.setdefault("MOCK_CONFIG", "true")
os.environ.setdefault("KEYCLOAK_ENABLED", "false")

from auth import TokenClaims, get_token_claims
import reinvention_ai_integration_hub.routers.chat as chat_router
from reinvention_ai_integration_hub.models.chat_completion import (
    ChatCompletionResponse,
)


def _completion(content: str) -> ChatCompletionResponse:
    return ChatCompletionResponse.model_validate(
        {
            "id": "chatcmpl-test",
            "object": "chat.completion",
            "created": 1710000000,
            "model": "test-model",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": content},
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": 5,
                "total_tokens": 15,
            },
        }
    )


class FakeJourneyBuilderService:
    def __init__(self) -> None:
        self.completion_calls = 0
        self.stream_calls = 0

    async def chat_completion(self, **kwargs):
        self.completion_calls += 1
        return _completion(f"answer-{self.completion_calls}")

    async def chat_completion_stream(self, **kwargs):
        self.stream_calls += 1
        yield "data: {\"delta\":\"hello\"}\n\n"
        yield "data: [DONE]\n\n"


class FakeCacheService:
    def __init__(self) -> None:
        self.responses = {}
        self.stream_payloads = {}
        self.semantic_responses = {}
        self.semantic_stream_payloads = {}
        self.get_calls = 0
        self.set_calls = 0
        self.get_text_calls = 0
        self.set_text_calls = 0
        self.last_invalidated_key = None
        self.last_invalidated_tenant = None

    def build_cache_key(self, tenant_id, request, variant="completion"):
        last_text = request.messages[-1].text_content.strip().lower()
        return f"{tenant_id}:{variant}:{last_text}"

    async def get(self, cache_key):
        self.get_calls += 1
        return self.responses.get(cache_key)

    async def set(self, cache_key, response, ttl_seconds=None):
        self.set_calls += 1
        self.responses[cache_key] = response
        return True

    async def get_semantic_completion(self, tenant_id, request, variant="completion"):
        return self.semantic_responses.get((tenant_id, variant)), 0.95

    async def store_semantic_completion(
        self, tenant_id, request, response, variant="completion", ttl_seconds=None
    ):
        self.semantic_responses[(tenant_id, variant)] = response
        return True

    async def get_text(self, cache_key):
        self.get_text_calls += 1
        return self.stream_payloads.get(cache_key)

    async def set_text(self, cache_key, payload, ttl_seconds=None):
        self.set_text_calls += 1
        self.stream_payloads[cache_key] = payload
        return True

    async def get_semantic_stream(self, tenant_id, request, variant="stream"):
        return self.semantic_stream_payloads.get((tenant_id, variant)), 0.95

    async def store_semantic_stream(
        self, tenant_id, request, payload, variant="stream", ttl_seconds=None
    ):
        self.semantic_stream_payloads[(tenant_id, variant)] = payload
        return True

    async def invalidate_key(self, cache_key):
        self.last_invalidated_key = cache_key
        existed = 1 if cache_key in self.responses or cache_key in self.stream_payloads else 0
        self.responses.pop(cache_key, None)
        self.stream_payloads.pop(cache_key, None)
        return existed

    async def invalidate_tenant(self, tenant_id):
        self.last_invalidated_tenant = tenant_id
        keys = [k for k in set(list(self.responses.keys()) + list(self.stream_payloads.keys())) if k.startswith(f"{tenant_id}:")]
        for key in keys:
            self.responses.pop(key, None)
            self.stream_payloads.pop(key, None)
        return len(keys)


def _build_client(monkeypatch):
    fake_service = FakeJourneyBuilderService()
    fake_cache = FakeCacheService()

    monkeypatch.setattr(chat_router, "_journey_builder_service", fake_service, raising=False)
    monkeypatch.setattr(chat_router, "_llm_cache_service", fake_cache, raising=False)

    app = FastAPI()
    app.include_router(chat_router.router)
    app.dependency_overrides[get_token_claims] = lambda: TokenClaims(
        realm_id="local",
        user_id="unit-test",
        token_str="token",
        raw={},
    )

    return TestClient(app), fake_service, fake_cache


def _payload(message: str, stream: bool = False):
    return {
        "model": "test-model",
        "messages": [{"role": "user", "content": message}],
        "journey_builder_mode": "conversational",
        "stream": stream,
    }


def _payload_with_conversation_id(message: str, conversation_id: str, stream: bool = False):
    payload = _payload(message, stream=stream)
    payload["conversation_id"] = conversation_id
    return payload


def test_non_stream_miss_then_hit(monkeypatch):
    client, fake_service, _ = _build_client(monkeypatch)
    headers = {"tenant-id": "tenant-a"}

    miss = client.post("/v1/chat/completions", headers=headers, json=_payload("Hello there"))
    assert miss.status_code == 200
    assert miss.headers["X-Cache"] == "MISS"
    assert miss.headers["X-Cache-Match"] == "semantic"

    hit = client.post("/v1/chat/completions", headers=headers, json=_payload("Hello there"))
    assert hit.status_code == 200
    assert hit.headers["X-Cache"] == "HIT"
    assert hit.headers["X-Cache-Match"] == "semantic"
    assert fake_service.completion_calls == 1


def test_non_stream_semantic_hit(monkeypatch):
    client, fake_service, fake_cache = _build_client(monkeypatch)
    headers = {"tenant-id": "tenant-a"}

    fake_cache.semantic_responses[("tenant-a", "completion")] = _completion(
        "semantic-hit"
    )

    hit = client.post(
        "/v1/chat/completions",
        headers=headers,
        json=_payload("generate welcome user email flow"),
    )
    assert hit.status_code == 200
    assert hit.headers["X-Cache"] == "HIT"
    assert hit.headers["X-Cache-Match"] == "semantic"
    assert fake_service.completion_calls == 0


def test_non_stream_bypass(monkeypatch):
    client, fake_service, fake_cache = _build_client(monkeypatch)
    headers = {"tenant-id": "tenant-a", "x-cache-bypass": "true"}

    resp = client.post("/v1/chat/completions", headers=headers, json=_payload("Bypass me"))
    assert resp.status_code == 200
    assert resp.headers["X-Cache"] == "BYPASS"
    assert fake_service.completion_calls == 1
    assert fake_cache.get_calls == 0
    assert fake_cache.set_calls == 0


def test_stream_miss_then_hit(monkeypatch):
    client, fake_service, _ = _build_client(monkeypatch)
    headers = {"tenant-id": "tenant-a"}

    miss = client.post("/v1/chat/completions/stream", headers=headers, json=_payload("Stream this", stream=True))
    assert miss.status_code == 200
    assert miss.headers["X-Cache"] == "MISS"
    assert miss.headers["X-Cache-Match"] == "semantic"
    assert "[DONE]" in miss.text

    hit = client.post("/v1/chat/completions/stream", headers=headers, json=_payload("Stream this", stream=True))
    assert hit.status_code == 200
    assert hit.headers["X-Cache"] == "HIT"
    assert hit.headers["X-Cache-Match"] == "semantic"
    assert "[DONE]" in hit.text
    assert fake_service.stream_calls == 1


def test_stream_semantic_hit(monkeypatch):
    client, fake_service, fake_cache = _build_client(monkeypatch)
    headers = {"tenant-id": "tenant-a"}

    fake_cache.semantic_stream_payloads[("tenant-a", "stream")] = (
        "data: {\"delta\":\"semantic\"}\n\ndata: [DONE]\n\n"
    )

    hit = client.post(
        "/v1/chat/completions/stream",
        headers=headers,
        json=_payload("generate welcome user email flow", stream=True),
    )
    assert hit.status_code == 200
    assert hit.headers["X-Cache"] == "HIT"
    assert hit.headers["X-Cache-Match"] == "semantic"
    assert "[DONE]" in hit.text
    assert fake_service.stream_calls == 0


def test_stream_bypass(monkeypatch):
    client, fake_service, fake_cache = _build_client(monkeypatch)
    headers = {"tenant-id": "tenant-a", "x-cache-bypass": "true"}

    resp = client.post("/v1/chat/completions/stream", headers=headers, json=_payload("Bypass stream", stream=True))
    assert resp.status_code == 200
    assert resp.headers["X-Cache"] == "BYPASS"
    assert fake_service.stream_calls == 1
    assert fake_cache.get_text_calls == 0
    assert fake_cache.set_text_calls == 0


def test_stream_hit_when_request_mutates_during_first_call(monkeypatch):
    client, fake_service, _ = _build_client(monkeypatch)
    headers = {"tenant-id": "tenant-a"}

    original_stream = fake_service.chat_completion_stream

    async def mutating_stream(**kwargs):
        request = kwargs["request"]
        request.messages[0].content = f"{request.messages[0].content} mutated-after-start"
        async for item in original_stream(**kwargs):
            yield item

    fake_service.chat_completion_stream = mutating_stream

    miss = client.post(
        "/v1/chat/completions/stream",
        headers=headers,
        json=_payload("Generate a quick migration execution checklist.", stream=True),
    )
    assert miss.status_code == 200
    assert miss.headers["X-Cache"] == "MISS"

    hit = client.post(
        "/v1/chat/completions/stream",
        headers=headers,
        json=_payload("Generate a quick migration execution checklist.", stream=True),
    )
    assert hit.status_code == 200
    assert hit.headers["X-Cache"] == "HIT"
    assert fake_service.stream_calls == 1


def test_stream_semantic_cache_only_for_first_prompt(monkeypatch):
    client, fake_service, _ = _build_client(monkeypatch)
    headers = {"tenant-id": "tenant-a"}

    miss = client.post(
        "/v1/chat/completions/stream",
        headers=headers,
        json=_payload_with_conversation_id(
            "Generate a quick migration execution checklist.",
            conversation_id="conv-1",
            stream=True,
        ),
    )
    assert miss.status_code == 200
    assert miss.headers["X-Cache"] == "MISS"

    second = client.post(
        "/v1/chat/completions/stream",
        headers=headers,
        json=_payload_with_conversation_id(
            "Now add rollback steps too.",
            conversation_id="conv-1",
            stream=True,
        ),
    )
    assert second.status_code == 200
    assert second.headers["X-Cache"] == "SKIP"
    assert second.headers["X-Cache-Match"] == "semantic-first-prompt-only"
    assert fake_service.stream_calls == 2


def test_non_stream_semantic_cache_skipped_for_ask_mode(monkeypatch):
    client, fake_service, _ = _build_client(monkeypatch)
    headers = {"tenant-id": "tenant-a"}

    payload = _payload("What is ITSM?")
    payload["ask_mode"] = True
    resp = client.post("/v1/chat/completions", headers=headers, json=payload)

    assert resp.status_code == 200
    assert resp.headers["X-Cache"] == "SKIP"
    assert resp.headers["X-Cache-Match"] == "semantic-journey-mode-only"
    assert fake_service.completion_calls == 1


def test_non_stream_semantic_cache_skipped_for_itsm_mode(monkeypatch):
    client, fake_service, _ = _build_client(monkeypatch)
    headers = {"tenant-id": "tenant-a"}

    payload = _payload("Resolve incident INC123")
    payload["itsm_mode"] = True
    resp = client.post("/v1/chat/completions", headers=headers, json=payload)

    assert resp.status_code == 200
    assert resp.headers["X-Cache"] == "SKIP"
    assert resp.headers["X-Cache-Match"] == "semantic-journey-mode-only"
    assert fake_service.completion_calls == 1


def test_stream_semantic_cache_skipped_for_workflow_ask_mode(monkeypatch):
    client, fake_service, _ = _build_client(monkeypatch)
    headers = {"tenant-id": "tenant-a"}

    payload = _payload("What happened in execution?", stream=True)
    payload["workflow_ask_mode"] = True
    payload["workflow_journey_id"] = "j-123"
    resp = client.post("/v1/chat/completions/stream", headers=headers, json=payload)

    assert resp.status_code == 200
    assert resp.headers["X-Cache"] == "SKIP"
    assert resp.headers["X-Cache-Match"] == "semantic-journey-mode-only"
    assert fake_service.stream_calls == 1


def test_invalidate_cache_by_key(monkeypatch):
    client, _, fake_cache = _build_client(monkeypatch)
    headers = {"tenant-id": "tenant-a"}

    fake_cache.responses["tenant-a:completion:foo"] = _completion("cached")

    resp = client.post(
        "/v1/chat/cache/invalidate",
        headers=headers,
        params={"cache_key": "tenant-a:completion:foo"},
    )
    assert resp.status_code == 200
    assert resp.json()["scope"] == "key"
    assert resp.json()["deleted"] == 1
    assert fake_cache.last_invalidated_key == "tenant-a:completion:foo"


def test_invalidate_cache_by_tenant(monkeypatch):
    client, _, fake_cache = _build_client(monkeypatch)
    headers = {"tenant-id": "tenant-a"}

    fake_cache.responses["tenant-a:completion:one"] = _completion("one")
    fake_cache.stream_payloads["tenant-a:stream:two"] = "data: [DONE]\n\n"
    fake_cache.responses["tenant-b:completion:three"] = _completion("three")

    resp = client.post("/v1/chat/cache/invalidate", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["scope"] == "tenant"
    assert resp.json()["deleted"] == 2
    assert fake_cache.last_invalidated_tenant == "tenant-a"

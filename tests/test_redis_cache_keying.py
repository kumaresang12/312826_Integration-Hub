import sys
from pathlib import Path

# Mirror path setup used in existing tests.
_src = Path(__file__).resolve().parent.parent / "src"
_pkg = _src / "reinvention_ai_integration_hub"
for p in (_src, _pkg):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from reinvention_ai_integration_hub.models.chat_completion import (
    ChatCompletionRequest,
    ChatMessage,
)
from reinvention_ai_integration_hub.services.redis_llm_cache_service import (
    RedisLlmCacheService,
)


def _request(content: str) -> ChatCompletionRequest:
    return ChatCompletionRequest(
        model="test-model",
        messages=[ChatMessage(role="user", content=content)],
    )


def test_semantically_equivalent_texts_generate_same_key():
    cache = RedisLlmCacheService()
    req_a = _request("What is the capital of France?")
    req_b = _request("what is, capital of france   ")

    key_a = cache.build_cache_key("tenant-a", req_a, variant="completion")
    key_b = cache.build_cache_key("tenant-a", req_b, variant="completion")

    assert key_a == key_b


def test_different_meaning_generates_different_key():
    cache = RedisLlmCacheService()
    req_a = _request("What is the capital of France?")
    req_b = _request("What is the capital of Germany?")

    key_a = cache.build_cache_key("tenant-a", req_a, variant="completion")
    key_b = cache.build_cache_key("tenant-a", req_b, variant="completion")

    assert key_a != key_b


def test_variant_changes_key():
    cache = RedisLlmCacheService()
    req = _request("Summarize this plan")

    key_completion = cache.build_cache_key("tenant-a", req, variant="completion")
    key_stream = cache.build_cache_key("tenant-a", req, variant="stream")

    assert key_completion != key_stream

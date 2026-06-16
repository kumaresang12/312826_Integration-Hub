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
from reinvention_ai_integration_hub.models.tenant_config import (
    LlmCacheConfig,
    TenantConfig,
)
from reinvention_ai_integration_hub.services.redis_llm_cache_service import (
    _migration_direction_compatible,
    _migration_direction_signature,
    _phase_step_compatible,
    _phase_step_signature,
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


def test_phase_step_signature_normalizes_words_and_digits():
    signature_a = _phase_step_signature(
        "Build a SQL Server to MongoDB migration journey with 4 phases and 3 steps per phase."
    )
    signature_b = _phase_step_signature(
        "Build a SQL Server to MongoDB migration journey with four phases and three steps per phase."
    )

    assert signature_a == "phase-step-meta:phases=4 steps_per_phase=3"
    assert signature_a == signature_b


def test_phase_step_signature_skips_unrelated_text():
    signature = _phase_step_signature(
        "Build a SQL Server to MongoDB migration journey with phases and steps."
    )

    assert signature == ""


def test_phase_step_counts_change_semantic_text():
    cache = RedisLlmCacheService()
    req_a = _request(
        "Build a SQL Server to MongoDB migration journey with 4 phases and 3 steps per phase."
    )
    req_b = _request(
        "Build a SQL Server to MongoDB migration journey with 3 phases and 5 steps per phase."
    )

    semantic_a = cache._build_semantic_text(req_a)
    semantic_b = cache._build_semantic_text(req_b)

    assert semantic_a != semantic_b
    assert "phase-step-meta:phases=4 steps_per_phase=3" in semantic_a
    assert "phase-step-meta:phases=3 steps_per_phase=5" in semantic_b


def test_phase_step_compatible_requires_same_counts_when_present():
    query = "Build migration with 4 phases and 3 steps per phase"
    same = "Build migration with four phases and three steps per phase"
    diff = "Build migration with 3 phases and 5 steps per phase"

    assert _phase_step_compatible(query, same) is True
    assert _phase_step_compatible(query, diff) is False


def test_phase_step_signature_extracts_from_embedded_meta_format():
    semantic_text = (
        "build journey migration mongodb per phase phases server sql steps to | "
        "phase-step-meta:phases=4 steps_per_phase=3"
    )

    assert _phase_step_signature(semantic_text) == "phase-step-meta:phases=4 steps_per_phase=3"


def test_phase_step_signature_supports_case_and_extended_number_words():
    text = "Build React to Angular migration journey with Three phases and twenty-one steps per phase."

    assert _phase_step_signature(text) == "phase-step-meta:phases=3 steps_per_phase=21"


def test_migration_direction_signature_detects_source_target():
    text = "Build a SQL Server to MongoDB migration journey with 4 phases and 3 steps per phase."

    assert (
        _migration_direction_signature(text)
        == "migration-direction-meta:source=sql_server target=mongodb"
    )


def test_migration_direction_reverse_is_incompatible():
    query = "Migrate React to Angular"
    reverse = "Migrate Angular to React"

    assert _migration_direction_compatible(query, reverse) is False


def test_migration_direction_signature_matches_migrate_and_build_forms():
    prompt_a = "Migrate SQL Server to MongoDB"
    prompt_b = "Build a SQL Server to MongoDB migration"

    sig_a = _migration_direction_signature(prompt_a)
    sig_b = _migration_direction_signature(prompt_b)

    assert sig_a == "migration-direction-meta:source=sql_server target=mongodb"
    assert sig_a == sig_b


def test_resolve_tenant_cache_settings_prefers_nested_llm_cache_config():
    cache = RedisLlmCacheService()
    tenant_config = TenantConfig(
        tenant_id="tenant-a",
        tenant_name="Tenant A",
        litellm_proxy_url="http://proxy",
        litellm_api_key="key",
        # Legacy value should be ignored when nested value exists.
        LLM_CACHE_ENABLED=False,
        llm_cache_config=LlmCacheConfig(
            LLM_CACHE_ENABLED=True,
            LLM_SEMANTIC_CACHE_ENABLED=False,
            LLM_CACHE_TTL_SECONDS=42,
            LLM_CACHE_KEY_PREFIX="nested-prefix",
        ),
    )

    class _Repo:
        def get_tenant_config(self, tenant_id: str):
            return tenant_config

    cache._tenant_config_repo = _Repo()
    settings = cache._resolve_tenant_cache_settings("tenant-a")

    assert settings.enabled is True
    assert settings.semantic_enabled is False
    assert settings.default_ttl_seconds == 42
    assert settings.key_prefix == "nested-prefix"


def test_resolve_tenant_cache_settings_falls_back_to_legacy_fields():
    cache = RedisLlmCacheService()
    tenant_config = TenantConfig(
        tenant_id="tenant-b",
        tenant_name="Tenant B",
        litellm_proxy_url="http://proxy",
        litellm_api_key="key",
        LLM_CACHE_ENABLED=False,
        LLM_CACHE_TTL_SECONDS=77,
    )

    class _Repo:
        def get_tenant_config(self, tenant_id: str):
            return tenant_config

    cache._tenant_config_repo = _Repo()
    settings = cache._resolve_tenant_cache_settings("tenant-b")

    assert settings.enabled is False
    assert settings.default_ttl_seconds == 77


def test_resolve_tenant_embedding_settings_prefers_nested_config():
    cache = RedisLlmCacheService()
    tenant_config = TenantConfig(
        tenant_id="tenant-c",
        tenant_name="Tenant C",
        litellm_proxy_url="http://proxy",
        litellm_api_key="key",
        semantic_cache_embedding_model="legacy-model",
        llm_cache_config=LlmCacheConfig(
            semantic_cache_embedding_model="nested-model",
        ),
    )

    class _Repo:
        def get_tenant_config(self, tenant_id: str):
            return tenant_config

    cache._tenant_config_repo = _Repo()
    resolved = cache._resolve_tenant_embedding_settings("tenant-c")

    assert resolved == ("http://proxy", "key", "nested-model")


def test_resolve_tenant_embedding_settings_falls_back_to_legacy_model():
    cache = RedisLlmCacheService()
    tenant_config = TenantConfig(
        tenant_id="tenant-d",
        tenant_name="Tenant D",
        litellm_proxy_url="http://proxy",
        litellm_api_key="key",
        semantic_cache_embedding_model="legacy-model",
    )

    class _Repo:
        def get_tenant_config(self, tenant_id: str):
            return tenant_config

    cache._tenant_config_repo = _Repo()
    resolved = cache._resolve_tenant_embedding_settings("tenant-d")

    assert resolved == ("http://proxy", "key", "legacy-model")


def test_resolve_tenant_cache_settings_reads_rerank_config():
    cache = RedisLlmCacheService()
    tenant_config = TenantConfig(
        tenant_id="tenant-e",
        tenant_name="Tenant E",
        litellm_proxy_url="http://proxy",
        litellm_api_key="key",
        llm_cache_config=LlmCacheConfig(
            LLM_SEMANTIC_RERANK_ENABLED=True,
            LLM_SEMANTIC_RERANK_MODEL="gpt-5-mini",
            LLM_SEMANTIC_RERANK_TOP_K=5,
            LLM_SEMANTIC_RERANK_TIMEOUT_SECONDS=12,
        ),
    )

    class _Repo:
        def get_tenant_config(self, tenant_id: str):
            return tenant_config

    cache._tenant_config_repo = _Repo()
    settings = cache._resolve_tenant_cache_settings("tenant-e")

    assert settings.semantic_rerank_enabled is True
    assert settings.semantic_rerank_model == "gpt-5-mini"
    assert settings.semantic_rerank_top_k == 5
    assert settings.semantic_rerank_timeout_seconds == 12

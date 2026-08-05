"""Unit tests for i18n locale resolution, translation catalog, and locale-aware caching."""

import sys
from pathlib import Path

# Mirror path setup used in existing tests.
_src = Path(__file__).resolve().parent.parent / "src"
_pkg = _src / "reinvention_ai_integration_hub"
for p in (_src, _pkg):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import pytest

from reinvention_ai_integration_hub.utils.locale import (
    DEFAULT_LOCALE,
    SUPPORTED_LOCALES,
    build_locale_instruction,
    event_message_key,
    event_status_key,
    is_english,
    resolve_locale,
    t,
)
from execution_service.models.requests import ExecuteJourneyRequest
from reinvention_ai_integration_hub.models.chat_completion import (
    ChatCompletionRequest,
    ChatMessage,
)
from reinvention_ai_integration_hub.services.redis_llm_cache_service import (
    RedisLlmCacheService,
    _request_locale,
)


def _request(locale=None) -> ChatCompletionRequest:
    return ChatCompletionRequest(
        model="test-model",
        messages=[ChatMessage(role="user", content="hello world")],
        locale=locale,
    )


# --------------------------------------------------------------------------- #
# resolve_locale
# --------------------------------------------------------------------------- #
class TestResolveLocale:
    def test_default_when_nothing_provided(self):
        assert resolve_locale(None, None, None) == "en"

    def test_body_locale_wins_over_header_and_accept_language(self):
        assert resolve_locale("fr", "de", "ja") == "fr"

    def test_x_locale_wins_over_accept_language(self):
        assert resolve_locale(None, "de", "ja") == "de"

    def test_accept_language_used_last(self):
        assert resolve_locale(None, None, "ja-JP,ja;q=0.9,en;q=0.8") == "ja"

    @pytest.mark.parametrize("locale", sorted(SUPPORTED_LOCALES))
    def test_supported_locales_pass_through(self, locale):
        assert resolve_locale(locale) == locale

    @pytest.mark.parametrize(
        "given,expected",
        [
            ("de-DE", "de"),
            ("ja-JP", "ja"),
            ("fr-CA", "fr"),
            ("pt-BR", "pt"),
            ("zh-CN", "zh"),
            ("it-IT", "it"),
        ],
    )
    def test_regional_variants_canonicalize_to_base(self, given, expected):
        assert resolve_locale(given) == expected

    @pytest.mark.parametrize("given", ["xx", "klingon", "", "  ", "zz-ZZ", "es"])
    def test_unknown_falls_back_to_english(self, given):
        assert resolve_locale(given) == "en"

    def test_case_insensitive(self):
        assert resolve_locale("FR") == "fr"
        assert resolve_locale("ZH-cn") == "zh"


# --------------------------------------------------------------------------- #
# is_english / build_locale_instruction
# --------------------------------------------------------------------------- #
class TestLocaleHelpers:
    def test_is_english(self):
        assert is_english("en") is True
        assert is_english("en-US") is True
        assert is_english("fr") is False

    def test_instruction_empty_for_english(self):
        assert build_locale_instruction("en") == ""

    @pytest.mark.parametrize("locale", ["de", "fr", "pt", "cs", "hu", "zh", "it", "ja"])
    def test_instruction_non_empty_for_other_locales(self, locale):
        instruction = build_locale_instruction(locale)
        assert instruction
        assert isinstance(instruction, str)


# --------------------------------------------------------------------------- #
# t() translation
# --------------------------------------------------------------------------- #
class TestTranslate:
    def test_returns_localized_string(self):
        assert t("agent_activity.context_gathering", "en") == "Context Gathering"
        assert t("agent_activity.context_gathering", "fr") != "Context Gathering"

    def test_falls_back_to_english_for_missing_locale(self):
        # Unknown locale resolves to en, so we get the English string.
        assert t("agent_activity.context_gathering", "xx") == "Context Gathering"

    def test_base_language_fallback(self):
        # de-DE should resolve to de.
        assert t("agent_activity.context_gathering", "de-DE") == t(
            "agent_activity.context_gathering", "de"
        )

    def test_unknown_key_returns_key(self):
        assert t("nonexistent.key", "en") == "nonexistent.key"

    def test_param_formatting(self):
        msg = t("journey.decision_recorded", "en", decision="approved", step_id="s1")
        assert "approved" in msg
        assert "s1" in msg

    def test_missing_param_degrades_gracefully(self):
        # Should not raise even if a param is missing.
        msg = t("journey.decision_recorded", "en")
        assert isinstance(msg, str)
        assert msg  # non-empty

    def test_plan_ready_prompt_localized_in_german(self):
        msg = t("journey.plan_ready_clarification", "de")
        assert "Ihr Plan" in msg
        assert "execute" not in msg.lower()

    def test_approved_prompt_localized_in_german(self):
        msg = t("journey.plan_approved_next_actions", "de")
        assert "genehmigt" in msg.lower()
        assert "Your plan has been approved" not in msg

    def test_post_execution_offer_question_localized_in_german(self):
        msg = t("journey.post_exec.question.presentation_or_document", "de")
        assert "Möchten Sie" in msg
        assert "Would you like" not in msg


# --------------------------------------------------------------------------- #
# event key lookups
# --------------------------------------------------------------------------- #
class TestEventKeys:
    def test_event_message_key_mapped(self):
        assert event_message_key("Context Gathering") == "agent_activity.context_gathering"

    def test_event_message_key_unmapped(self):
        assert event_message_key("Totally Unknown Label") is None

    def test_event_status_key_mapped(self):
        assert event_status_key("Thinking") == "agent_activity.status.thinking"

    def test_event_status_key_unmapped(self):
        assert event_status_key("Totally Unknown Status") is None


# --------------------------------------------------------------------------- #
# locale-aware caching
# --------------------------------------------------------------------------- #
class TestLocaleAwareCache:
    def test_request_locale_defaults_to_english(self):
        assert _request_locale(_request(None)) == "en"

    def test_request_locale_canonicalizes(self):
        assert _request_locale(_request("ja-JP")) == "ja"

    def test_build_cache_key_differs_per_locale(self):
        svc = RedisLlmCacheService()
        key_en = svc.build_cache_key("tenant-1", _request("en"))
        key_ja = svc.build_cache_key("tenant-1", _request("ja"))
        key_fr = svc.build_cache_key("tenant-1", _request("fr"))
        assert key_en != key_ja
        assert key_en != key_fr
        assert key_ja != key_fr

    def test_build_cache_key_none_equals_english(self):
        svc = RedisLlmCacheService()
        assert svc.build_cache_key("tenant-1", _request(None)) == svc.build_cache_key(
            "tenant-1", _request("en")
        )

    def test_build_cache_key_regional_variant_matches_base(self):
        svc = RedisLlmCacheService()
        assert svc.build_cache_key("tenant-1", _request("ja-JP")) == svc.build_cache_key(
            "tenant-1", _request("ja")
        )

    def test_semantic_entry_id_differs_per_locale(self):
        svc = RedisLlmCacheService()
        id_en = svc._semantic_entry_id("t1", "completion", "text", "hello", locale="en")
        id_ja = svc._semantic_entry_id("t1", "completion", "text", "hello", locale="ja")
        assert id_en != id_ja


# --------------------------------------------------------------------------- #
# Canvas contract: preferredLanguage request field
# --------------------------------------------------------------------------- #
class TestPreferredLanguageField:
    def test_preferred_language_populates_locale(self):
        req = ChatCompletionRequest(
            model="test-model",
            messages=[ChatMessage(role="user", content="hi")],
            **{"preferredLanguage": "de"},
        )
        assert req.locale == "de"

    def test_locale_key_still_accepted(self):
        req = ChatCompletionRequest(
            model="test-model",
            messages=[ChatMessage(role="user", content="hi")],
            locale="cs",
        )
        assert req.locale == "cs"

    @pytest.mark.parametrize("code", ["de", "fr", "pt", "cs", "hu", "zh", "it", "ja", "en"])
    def test_canvas_codes_supported(self, code):
        assert resolve_locale(code) == code


class TestExecutionPreferredLanguageField:
    def test_execution_preferred_language_populates_locale(self):
        req = ExecuteJourneyRequest(**{"preferredLanguage": "fr"})
        assert req.locale == "fr"

    def test_execution_locale_key_still_accepted(self):
        req = ExecuteJourneyRequest(locale="de")
        assert req.locale == "de"

    def test_execution_preferred_language_drives_journey_start_translation(self):
        req = ExecuteJourneyRequest(**{"preferredLanguage": "fr"})
        resolved = resolve_locale(req.locale, None, None)
        msg = t(
            "journey_lifecycle.journey_run_started",
            resolved,
            total_steps=2,
            max_concurrent=10,
        )
        assert "Démarrage" in msg
        assert "Starting execution" not in msg


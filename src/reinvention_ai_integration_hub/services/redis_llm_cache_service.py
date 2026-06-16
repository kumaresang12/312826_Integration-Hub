"""Redis cache service for chat completion responses."""

import asyncio
from array import array
from dataclasses import dataclass
import hashlib
import importlib
import json
import logging
import os
import re
import time
import unicodedata
from typing import Any
import requests

from models.chat_completion import ChatCompletionRequest, ChatCompletionResponse
from repositories.tenant_config_repository import TenantConfigRepository

_REDISVL_IMPORT_ERROR = ""

try:  # pragma: no cover - runtime import to keep optional dependency optional
    _redisvl_index_mod = importlib.import_module("redisvl.index")
    _redisvl_query_mod = importlib.import_module("redisvl.query")
    _redisvl_filter_mod = importlib.import_module("redisvl.query.filter")
    _redisvl_schema_mod = importlib.import_module("redisvl.schema")
    SearchIndex = getattr(_redisvl_index_mod, "SearchIndex")
    VectorRangeQuery = getattr(_redisvl_query_mod, "VectorRangeQuery")
    Tag = getattr(_redisvl_filter_mod, "Tag")
    IndexSchema = getattr(_redisvl_schema_mod, "IndexSchema")
except Exception as exc:  # pragma: no cover - graceful fallback when dependency missing
    SearchIndex = None
    VectorRangeQuery = None
    Tag = None
    IndexSchema = None
    _REDISVL_IMPORT_ERROR = str(exc)

try:
    import redis
except Exception:  # pragma: no cover - graceful fallback when dependency missing
    redis = None


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class _TenantCacheSettings:
    enabled: bool
    default_ttl_seconds: int
    key_prefix: str
    redis_url: str
    semantic_enabled: bool
    semantic_distance_threshold: float
    semantic_min_text_len: int
    semantic_index_name: str
    embedding_timeout_seconds: int
    embedding_dims: int | None
    embedding_max_input_chars: int
    semantic_debug_top_k: int
    semantic_rerank_enabled: bool
    semantic_rerank_model: str
    semantic_rerank_top_k: int
    semantic_rerank_timeout_seconds: int


_DEFAULT_CACHE_SETTINGS = _TenantCacheSettings(
    enabled=True,
    default_ttl_seconds=3600,
    key_prefix="ih:llm-cache:v1",
    redis_url="redis://redis:6379/0",
    semantic_enabled=True,
    semantic_distance_threshold=max(0.0, 1.0 - 0.92),
    semantic_min_text_len=8,
    semantic_index_name="llmcache",
    embedding_timeout_seconds=10,
    embedding_dims=None,
    embedding_max_input_chars=2048,
    semantic_debug_top_k=3,
    semantic_rerank_enabled=False,
    semantic_rerank_model="",
    semantic_rerank_top_k=3,
    semantic_rerank_timeout_seconds=10,
)

_SEMANTIC_STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "in",
    "is",
    "it",
    "of",
    "on",
    "or",
    "that",
    "the",
    "to",
    "was",
    "were",
    "with",
}

_COUNT_WORDS = {
    "zero": "0",
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "six": "6",
    "seven": "7",
    "eight": "8",
    "nine": "9",
    "ten": "10",
}

_NUMBER_WORD_VALUES = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}

_NUMBER_TENS = {"twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"}

_PHASE_COUNT_RE = re.compile(
    r"\b(?P<count>\d+|[a-z]+(?:[\s-][a-z]+){0,2})\s+phases?\b",
    re.I,
)
_STEP_COUNT_RE = re.compile(
    r"\b(?P<count>\d+|[a-z]+(?:[\s-][a-z]+){0,2})\s+(?:steps?|activities?)\s+per\s+phase\b",
    re.I,
)
_PHASE_META_RE = re.compile(r"\bphases\s*=\s*(?P<count>\d+)\b", re.I)
_STEP_META_RE = re.compile(r"\bsteps_per_phase\s*=\s*(?P<count>\d+)\b", re.I)
_MIGRATION_SRC_META_RE = re.compile(r"\bsource\s*=\s*(?P<source>[a-z0-9_]+)\b", re.I)
_MIGRATION_TGT_META_RE = re.compile(r"\btarget\s*=\s*(?P<target>[a-z0-9_]+)\b", re.I)

_MIGRATION_TO_RE = re.compile(
    r"\b(?P<source>[a-z0-9][a-z0-9\s&+./-]{1,60}?)\s+to\s+(?P<target>[a-z0-9][a-z0-9\s&+./-]{1,60}?)\s+"
    r"(?:migration|transition|modernization|implementation|conversion|journey|workflow|roadmap|plan|strategy)\b",
    re.I,
)
_MIGRATE_VERB_RE = re.compile(
    r"\bmigrate\s+(?P<source>[a-z0-9][a-z0-9\s&+./-]{1,60}?)\s+to\s+(?P<target>[a-z0-9][a-z0-9\s&+./-]{1,60}?)\b",
    re.I,
)
_FROM_TO_RE = re.compile(
    r"\bfrom\s+(?P<source>[a-z0-9][a-z0-9\s&+./-]{1,60}?)\s+to\s+(?P<target>[a-z0-9][a-z0-9\s&+./-]{1,60}?)\b",
    re.I,
)

_MIGRATION_LEADING_WORDS = {
    "a",
    "an",
    "the",
    "build",
    "create",
    "design",
    "generate",
    "prepare",
    "develop",
    "migrate",
    "migration",
    "journey",
    "workflow",
    "roadmap",
    "plan",
    "strategy",
    "transition",
    "implementation",
    "modernization",
    "convert",
}

def _to_bool(value: str | None, default: bool = True) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _normalize_value(value: Any) -> Any:
    """Normalize payload values so equivalent whitespace does not change cache keys."""
    if isinstance(value, str):
        return " ".join(value.split())
    if isinstance(value, list):
        return [_normalize_value(v) for v in value]
    if isinstance(value, dict):
        return {k: _normalize_value(value[k]) for k in sorted(value.keys())}
    return value


def _vector_to_redis_bytes(vector: list[float]) -> bytes:
    """Encode vector as float32 bytes for Redis hash vector fields."""
    return array("f", (float(v) for v in vector)).tobytes()


def _coerce_distance(value: Any) -> float | None:
    """Normalize distance values returned by Redis/RedisVL across versions."""
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return None
        try:
            return float(stripped)
        except Exception:
            return None
    return None


def _distance_to_similarity(value: Any) -> float | None:
    distance = _coerce_distance(value)
    if distance is None:
        return None
    return max(0.0, 1.0 - distance)


def _extract_distance_from_row(row: dict[str, Any]) -> float | None:
    for key in (
        "vector_distance",
        "distance",
        "prompt_vector_score",
        "__prompt_vector_score",
    ):
        value = _coerce_distance(row.get(key))
        if value is not None:
            return value
    return None


def _strip_semantic_signatures_for_log(text: str) -> str:
    """Remove internal semantic signature fragments from log-friendly prompt text."""
    parts = [p.strip() for p in str(text or "").split(" | ") if p.strip()]
    filtered = [
        p
        for p in parts
        if not (
            p.lower().startswith("phase-step-meta:")
            or p.lower().startswith("migration-direction-meta:")
        )
    ]
    if not filtered:
        return str(text or "")
    return " | ".join(filtered)


def _candidate_match_kind(query_text: str, candidate_text: str) -> str:
    phase_ok = _phase_step_compatible(query_text, candidate_text)
    direction_ok = _migration_direction_compatible(query_text, candidate_text)
    if phase_ok and direction_ok:
        return "phase_and_direction"
    if phase_ok and not direction_ok:
        return "phase_only"
    if not phase_ok and direction_ok:
        return "direction_only"
    return "no_structured_match"


def _candidate_label(index: int) -> str:
    if 0 <= index < 26:
        return chr(ord("a") + index)
    return str(index + 1)


def _semantic_candidate_debug_rows(
    query_text: str,
    rows: list[dict[str, Any]],
    limit: int,
) -> list[dict[str, Any]]:
    debug_rows: list[dict[str, Any]] = []
    for idx, row in enumerate(rows[: max(1, limit)]):
        candidate_prompt = str(row.get("prompt") or "")
        candidate_prompt_for_log = _strip_semantic_signatures_for_log(candidate_prompt)
        distance = _extract_distance_from_row(row)
        similarity = _distance_to_similarity(distance)
        debug_row: dict[str, Any] = {
            "idx": idx,
            "label": _candidate_label(idx),
            "entry_id": str(row.get("entry_id") or ""),
            "match_kind": _candidate_match_kind(query_text, candidate_prompt),
            "prompt": candidate_prompt_for_log,
        }
        if distance is not None:
            debug_row["distance"] = round(distance, 6)
        if similarity is not None:
            debug_row["similarity"] = round(similarity, 6)
        debug_rows.append(debug_row)
    return debug_rows


def _format_candidate_list_pretty(rows: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    for row in rows:
        lines.append(
            f"{row.get('label')}) similarity={row.get('similarity', 'n/a')} distance={row.get('distance', 'n/a')} kind={row.get('match_kind', 'unknown')} prompt={row.get('prompt', '')}"
        )
    return "\n".join(lines)


def _match_prompt_and_kind(rows: list[dict[str, Any]], entry_id: str) -> tuple[str, str] | None:
    if not entry_id:
        return None
    for row in rows:
        if str(row.get("entry_id") or "") == entry_id:
            return str(row.get("prompt") or ""), str(row.get("match_kind") or "unknown")
    return None


def _semantic_tokens(text: str) -> list[str]:
    normalized = unicodedata.normalize("NFKC", text).lower()
    normalized = normalized.replace("&", " and ")
    normalized = re.sub(r"[_\-/]+", " ", normalized)
    normalized = re.sub(r"[^\w\s]", " ", normalized)
    normalized = re.sub(r"\s+", " ", normalized).strip()
    if not normalized:
        return []
    return [tok for tok in normalized.split(" ") if tok and tok not in _SEMANTIC_STOP_WORDS]


def _semantic_normalize_text(text: str) -> str:
    tokens = _semantic_tokens(text)
    if not tokens:
        return ""
    # Bag-of-words style normalization makes equivalent phrasing more likely to map to one key.
    return " ".join(sorted(tokens))


def _normalize_count_token(token: str) -> str:
    return _COUNT_WORDS.get(token.strip().lower(), token.strip().lower())


def _parse_count_token(token: str) -> str | None:
    """Parse numeric tokens from digits or number words (e.g. Three, twenty-one)."""
    normalized = token.strip().lower().replace("-", " ")
    if not normalized:
        return None

    if normalized.isdigit():
        try:
            return str(int(normalized))
        except Exception:
            return None

    parts = [p for p in normalized.split() if p]
    if not parts:
        return None

    if len(parts) == 1:
        value = _NUMBER_WORD_VALUES.get(parts[0])
        return str(value) if value is not None else None

    if len(parts) == 2 and parts[0] in _NUMBER_TENS and parts[1] in _NUMBER_WORD_VALUES:
        ones = _NUMBER_WORD_VALUES[parts[1]]
        if 0 <= ones <= 9:
            return str(_NUMBER_WORD_VALUES[parts[0]] + ones)

    return None


def _entity_slug(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).lower().strip()
    normalized = re.sub(r"[\s&+./-]+", "_", normalized)
    normalized = re.sub(r"[^a-z0-9_]", "", normalized)
    normalized = re.sub(r"_+", "_", normalized).strip("_")
    return normalized


def _normalize_migration_entity(value: str) -> str:
    """Trim instruction boilerplate around source/target system names."""
    normalized = unicodedata.normalize("NFKC", value).lower().strip()
    normalized = re.sub(r"[^a-z0-9\s&+./-]", " ", normalized)
    normalized = re.sub(r"\s+", " ", normalized).strip()
    if not normalized:
        return ""

    tokens = normalized.split(" ")
    while tokens and tokens[0] in _MIGRATION_LEADING_WORDS:
        tokens.pop(0)
    while tokens and tokens[-1] in _MIGRATION_LEADING_WORDS:
        tokens.pop()
    if not tokens:
        return ""

    return _entity_slug(" ".join(tokens))


def _migration_direction_signature(text: str) -> str:
    normalized_text = unicodedata.normalize("NFKC", text).lower()

    src_meta = _MIGRATION_SRC_META_RE.search(normalized_text)
    tgt_meta = _MIGRATION_TGT_META_RE.search(normalized_text)
    if src_meta and tgt_meta:
        source = _normalize_migration_entity(src_meta.group("source"))
        target = _normalize_migration_entity(tgt_meta.group("target"))
        if source and target:
            return f"migration-direction-meta:source={source} target={target}"

    match = _MIGRATION_TO_RE.search(normalized_text)
    if match is None:
        match = _MIGRATE_VERB_RE.search(normalized_text)
    if match is None:
        match = _FROM_TO_RE.search(normalized_text)
    if match is None:
        return ""

    source = _normalize_migration_entity(match.group("source"))
    target = _normalize_migration_entity(match.group("target"))
    if not source or not target:
        return ""
    return f"migration-direction-meta:source={source} target={target}"


def _phase_step_signature(text: str) -> str:
    normalized_text = unicodedata.normalize("NFKC", text).lower()

    # First, support the already-embedded signature format used in semantic text.
    # Example: "... | phase-step-meta:phases=4 steps_per_phase=3"
    phase_meta = _PHASE_META_RE.search(normalized_text)
    step_meta = _STEP_META_RE.search(normalized_text)
    if phase_meta or step_meta:
        parts: list[str] = []
        if phase_meta:
            parts.append(f"phases={phase_meta.group('count')}")
        if step_meta:
            parts.append(f"steps_per_phase={step_meta.group('count')}")
        return "phase-step-meta:" + " ".join(parts)

    phase_match = _PHASE_COUNT_RE.search(normalized_text)
    step_match = _STEP_COUNT_RE.search(normalized_text)

    parts: list[str] = []
    if phase_match:
        parsed_phase = _parse_count_token(phase_match.group("count"))
        if parsed_phase is not None:
            parts.append(f"phases={parsed_phase}")
    if step_match:
        parsed_steps = _parse_count_token(step_match.group("count"))
        if parsed_steps is not None:
            parts.append(f"steps_per_phase={parsed_steps}")
    if not parts:
        return ""
    return "phase-step-meta:" + " ".join(parts)


def _phase_step_compatible(query_text: str, candidate_text: str) -> bool:
    """Require exact phase/step signature match when query carries those counts."""
    query_sig = _phase_step_signature(query_text)
    if not query_sig:
        return True
    candidate_sig = _phase_step_signature(candidate_text)
    if not candidate_sig:
        return False
    return query_sig == candidate_sig


def _migration_direction_compatible(query_text: str, candidate_text: str) -> bool:
    """Require exact source/target direction match when query carries migration direction."""
    query_sig = _migration_direction_signature(query_text)
    if not query_sig:
        return True
    candidate_sig = _migration_direction_signature(candidate_text)
    if not candidate_sig:
        return False
    return query_sig == candidate_sig


def _semantic_text_with_signature(text: str) -> str:
    normalized_text = _semantic_normalize_text(text)
    signatures = [
        sig
        for sig in (
            _phase_step_signature(text),
            _migration_direction_signature(text),
        )
        if sig
    ]
    if not signatures:
        return normalized_text
    signature = " | ".join(signatures)
    if not normalized_text:
        return signature
    return f"{normalized_text} | {signature}"


def _semantic_content_signature(content: Any) -> str:
    if content is None:
        return ""

    if isinstance(content, str):
        return _semantic_text_with_signature(content)

    if isinstance(content, list):
        text_parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                text_parts.append(item)
                continue
            if isinstance(item, dict):
                txt = item.get("text")
                if isinstance(txt, str):
                    text_parts.append(txt)
        return _semantic_text_with_signature(" ".join(text_parts))

    if isinstance(content, dict):
        canonical = json.dumps(_normalize_value(content), sort_keys=True, separators=(",", ":"))
        return _semantic_text_with_signature(canonical)

    return _semantic_text_with_signature(str(content))


def _normalize_message_for_cache(message: Any) -> dict[str, Any]:
    msg = message.model_dump(mode="json", exclude_none=True)
    return {
        "role": str(msg.get("role", "")).strip().lower(),
        "name": _semantic_normalize_text(str(msg.get("name", ""))),
        "tool_call_id": str(msg.get("tool_call_id", "")).strip().lower(),
        "semantic_content": _semantic_content_signature(msg.get("content")),
        "tool_calls": _normalize_value(msg.get("tool_calls", [])),
    }


def _normalize_document_for_cache(document: Any) -> dict[str, str]:
    doc = document.model_dump(mode="json", exclude_none=True)
    return {
        "ingestion_id": str(doc.get("ingestion_id", "")).strip(),
        "document_name": _semantic_normalize_text(str(doc.get("document_name", ""))),
        "document_type": str(doc.get("document_type", "")).strip().lower(),
    }


class LiteLLMTextVectorizer:
    """Vectorizer adapter that generates embeddings via LiteLLM /v1/embeddings."""

    def __init__(
        self,
        model: str,
        proxy_url: str,
        api_key: str,
        timeout_seconds: int = 10,
        dims: int | None = None,
        max_input_chars: int | None = None,
    ) -> None:
        self.model = model
        self.proxy_url = proxy_url.rstrip("/")
        self.api_key = api_key
        self.timeout_seconds = timeout_seconds
        self.dims = dims
        self.max_input_chars = max_input_chars if (max_input_chars or 0) > 0 else None

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _embeddings_endpoint(self) -> str:
        """Build embeddings endpoint that works for both host and /v1 proxy URLs."""
        if self.proxy_url.endswith("/v1"):
            return f"{self.proxy_url}/embeddings"
        return f"{self.proxy_url}/v1/embeddings"

    def _prepare_input_text(self, text: str) -> str:
        prepared = " ".join(text.split())
        if self.max_input_chars is None or len(prepared) <= self.max_input_chars:
            return prepared
        return prepared[-self.max_input_chars :]

    def _extract_provider_max_len(self, response_text: str) -> int | None:
        match = re.search(r"expected\s+maxLength\s*:\s*(\d+)", response_text or "", re.I)
        if not match:
            return None
        try:
            limit = int(match.group(1))
            return limit if limit > 0 else None
        except Exception:
            return None

    def _post_embeddings(self, endpoint: str, payload: dict[str, Any]) -> list[list[float]]:
        resp = requests.post(
            endpoint,
            headers=self._headers(),
            json=payload,
            timeout=self.timeout_seconds,
        )
        try:
            resp.raise_for_status()
        except requests.HTTPError as exc:
            response_body = ""
            try:
                response_body = resp.text
            except Exception:
                response_body = "<unavailable>"
            logger.debug(
                "[LLM_CACHE] LiteLLM embeddings request failed status=%s model=%s body=%s",
                resp.status_code,
                self.model,
                response_body,
            )
            raise exc

        body = resp.json()
        data = body.get("data") or []
        vectors: list[list[float]] = []
        for row in data:
            emb = row.get("embedding")
            if isinstance(emb, list):
                vectors.append([float(v) for v in emb])
        if vectors:
            preview_len = min(8, len(vectors[0]))
            logger.debug(
                "[LLM_CACHE] LiteLLM embeddings success model=%s endpoint=%s vectors=%s dims=%s first_vector_preview=%s",
                self.model,
                endpoint,
                len(vectors),
                len(vectors[0]),
                vectors[0][:preview_len],
            )
        return vectors

    def _embedding_call(self, inputs: list[str]) -> list[list[float]]:
        if not inputs:
            return []
        endpoint = self._embeddings_endpoint()
        prepared_inputs = [self._prepare_input_text(item) for item in inputs]
        payload_input: str | list[str] = (
            prepared_inputs[0] if len(prepared_inputs) == 1 else prepared_inputs
        )
        payload = {"model": self.model, "input": payload_input}
        try:
            return self._post_embeddings(endpoint, payload)
        except requests.HTTPError as exc:
            status_code = exc.response.status_code if exc.response is not None else None
            if status_code != 400 or len(prepared_inputs) != 1:
                raise

            error_text = exc.response.text if exc.response is not None else ""
            max_len = self._extract_provider_max_len(error_text)
            fallback_inputs = list(prepared_inputs)
            if max_len is not None and len(prepared_inputs[0]) > max_len:
                trimmed = prepared_inputs[0][-max_len:]
                fallback_inputs = [trimmed]
                try:
                    return self._post_embeddings(
                        endpoint,
                        {"model": self.model, "input": trimmed},
                    )
                except requests.HTTPError:
                    pass

            fallback_payload = {"model": self.model, "input": fallback_inputs}
            return self._post_embeddings(endpoint, fallback_payload)

    def embed(self, content: Any) -> list[float]:
        text = content if isinstance(content, str) else str(content)
        vectors = self._embedding_call([text])
        if not vectors:
            raise ValueError("Empty embedding returned from LiteLLM")
        if self.dims is None:
            self.dims = len(vectors[0])
        return vectors[0]

    def embed_many(self, contents: list[Any], batch_size: int = 10) -> list[list[float]]:
        if not contents:
            return []

        text_inputs = [item if isinstance(item, str) else str(item) for item in contents]
        vectors: list[list[float]] = []
        for idx in range(0, len(text_inputs), max(1, batch_size)):
            batch = text_inputs[idx : idx + max(1, batch_size)]
            vectors.extend(self._embedding_call(batch))
        if vectors and self.dims is None:
            self.dims = len(vectors[0])
        return vectors

    def ensure_dims(self) -> int:
        if self.dims is None:
            _ = self.embed("dimension probe")
        if self.dims is None:
            raise ValueError("Unable to infer embedding dimensions from LiteLLM")
        return self.dims


class LiteLLMSemanticReranker:
    """Select the best semantic candidate using a LiteLLM chat completion."""

    def __init__(
        self,
        model: str,
        proxy_url: str,
        api_key: str,
        timeout_seconds: int,
    ) -> None:
        self.model = model.strip()
        self.proxy_url = proxy_url.rstrip("/")
        self.api_key = api_key
        self.timeout_seconds = max(1, int(timeout_seconds))
        self._last_model_response = ""
        self._last_decision: int | None = None

    def get_last_trace(self) -> tuple[str, int | None]:
        return self._last_model_response, self._last_decision

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _chat_completions_endpoints(self) -> list[str]:
        # Match the connector's working path first, then try OpenAI-style /v1 fallback.
        primary = f"{self.proxy_url}/chat/completions"
        if self.proxy_url.endswith("/v1"):
            return [primary]
        return [primary, f"{self.proxy_url}/v1/chat/completions"]

    def _payload_variants(self, payload: dict[str, Any]) -> list[dict[str, Any]]:
        variants: list[dict[str, Any]] = [payload]

        # Some providers behind LiteLLM reject temperature for specific models.
        no_temperature = dict(payload)
        no_temperature.pop("temperature", None)
        variants.append(no_temperature)

        # Keep the response small and deterministic if provider expects explicit cap.
        with_token_cap = dict(no_temperature)
        with_token_cap["max_tokens"] = 64
        variants.append(with_token_cap)
        return variants

    def _post_chat_with_fallback(self, payload: dict[str, Any]) -> dict[str, Any]:
        last_error: Exception | None = None
        for endpoint in self._chat_completions_endpoints():
            for attempt_idx, payload_variant in enumerate(self._payload_variants(payload), start=1):
                resp = requests.post(
                    endpoint,
                    headers=self._headers(),
                    json=payload_variant,
                    timeout=self.timeout_seconds,
                )
                try:
                    resp.raise_for_status()
                    if attempt_idx > 1:
                        logger.info(
                            "[LLM_CACHE][semantic][rerank] fallback_payload_succeeded endpoint=%s attempt=%s",
                            endpoint,
                            attempt_idx,
                        )
                    return resp.json()
                except requests.HTTPError as exc:
                    last_error = exc
                    body_preview = ""
                    try:
                        body_preview = (resp.text or "")[:1000]
                    except Exception:
                        body_preview = "<unavailable>"
                    logger.warning(
                        "[LLM_CACHE][semantic][rerank] chat_completion_http_error endpoint=%s attempt=%s status=%s body=%s",
                        endpoint,
                        attempt_idx,
                        resp.status_code,
                        body_preview,
                    )
                    # Try next variant/endpoint; only fail after all attempts.
                    continue

        if last_error is not None:
            raise last_error
        raise RuntimeError("Rerank LiteLLM request failed without HTTP response")

    def _extract_best_index(self, content: str, max_index: int) -> int | None:
        if not content:
            return None

        try:
            parsed = json.loads(content)
            if isinstance(parsed, dict):
                value = parsed.get("best_index")
                if isinstance(value, int) and 0 <= value < max_index:
                    return value
                if isinstance(value, str) and value.strip().isdigit():
                    idx = int(value.strip())
                    if 0 <= idx < max_index:
                        return idx
        except Exception:
            pass

        match = re.search(r'"best_index"\s*:\s*(\d+)', content)
        if not match:
            match = re.search(r"\b(\d+)\b", content)
        if not match:
            return None
        idx = int(match.group(1))
        return idx if 0 <= idx < max_index else None

    def _extract_rerank_decision(self, content: str, max_index: int) -> int | None:
        """Return best index, or -1 when model explicitly says no semantic match."""
        if not content:
            return None

        try:
            parsed = json.loads(content)
            if isinstance(parsed, dict):
                is_match = parsed.get("is_match")
                if isinstance(is_match, bool) and not is_match:
                    return -1

                value = parsed.get("best_index")
                if isinstance(value, int):
                    if value == -1:
                        return -1
                    if 0 <= value < max_index:
                        return value
                if isinstance(value, str):
                    stripped = value.strip().lower()
                    if stripped in {"-1", "none", "no_match", "nomatch"}:
                        return -1
                    if stripped.isdigit():
                        idx = int(stripped)
                        if 0 <= idx < max_index:
                            return idx
        except Exception:
            pass

        lowered = content.lower()
        if "no_match" in lowered or '"best_index":-1' in lowered or '"best_index": -1' in lowered:
            return -1

        return self._extract_best_index(content, max_index)

    def pick_best_index(self, query: str, candidates: list[str]) -> int | None:
        if not candidates:
            self._last_model_response = ""
            self._last_decision = None
            return None

        prompt = {
            "query": query,
            "candidates": [
                {"index": idx, "text": text}
                for idx, text in enumerate(candidates)
            ],
            "task": (
                "Select the candidate index that is the best semantic match to the query. "
                "If no candidate is semantically equivalent, return -1 and set is_match=false. "
                "Prioritize intent and constraints over surface wording."
            ),
            "output": {
                "best_index": "integer (0..N-1 or -1)",
                "is_match": "boolean",
            },
        }
        payload = {
            "model": self.model,
            "temperature": 0,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a semantic reranker. Respond only as strict JSON with one key: "
                        "best_index and one key is_match. Use best_index=-1 and is_match=false when no candidate truly matches."
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(prompt, ensure_ascii=True),
                },
            ],
        }

        body = self._post_chat_with_fallback(payload)
        choices = body.get("choices") or []
        if not choices:
            self._last_model_response = ""
            self._last_decision = None
            return None
        message = choices[0].get("message") or {}
        content = message.get("content")
        if isinstance(content, list):
            content = " ".join(
                str(item.get("text", "")) if isinstance(item, dict) else str(item)
                for item in content
            )
        response_text = str(content or "")
        decision = self._extract_rerank_decision(response_text, len(candidates))
        self._last_model_response = response_text
        self._last_decision = decision
        return decision


class RedisLlmCacheService:
    """Exact-match cache around request payloads and chat completion responses."""

    def __init__(self) -> None:
        self._default_settings = _DEFAULT_CACHE_SETTINGS
        self.enabled = self._default_settings.enabled
        self.default_ttl_seconds = self._default_settings.default_ttl_seconds
        self.key_prefix = self._default_settings.key_prefix
        self.redis_url = self._default_settings.redis_url
        self.semantic_enabled = self._default_settings.semantic_enabled
        self.semantic_distance_threshold = self._default_settings.semantic_distance_threshold
        self.semantic_min_text_len = self._default_settings.semantic_min_text_len
        self.semantic_index_name = self._default_settings.semantic_index_name
        self.embedding_timeout_seconds = self._default_settings.embedding_timeout_seconds
        self.embedding_dims = self._default_settings.embedding_dims
        self.embedding_max_input_chars = self._default_settings.embedding_max_input_chars
        self.semantic_debug_top_k = self._default_settings.semantic_debug_top_k
        self.semantic_rerank_enabled = self._default_settings.semantic_rerank_enabled
        self.semantic_rerank_model = self._default_settings.semantic_rerank_model
        self.semantic_rerank_top_k = self._default_settings.semantic_rerank_top_k
        self.semantic_rerank_timeout_seconds = self._default_settings.semantic_rerank_timeout_seconds
        self._semantic_indexes: dict[tuple[str, str], Any] = {}
        self._redis_search_supported_urls: dict[str, bool] = {}
        self._vectorizers: dict[tuple[str, str, str], LiteLLMTextVectorizer] = {}
        self._tenant_config_repo: TenantConfigRepository | None = None
        self._clients: dict[str, Any] = {}
        self._disabled_reason = ""

        if redis is None:
            self.enabled = False
            self._disabled_reason = "redis package not installed"
            logger.warning(
                "[LLM_CACHE] Disabled because redis package is unavailable"
            )
        if SearchIndex is None or VectorRangeQuery is None or Tag is None or IndexSchema is None:
            self.semantic_enabled = False
            logger.warning(
                "[LLM_CACHE] Semantic cache disabled because redisvl dependencies are unavailable: %s",
                _REDISVL_IMPORT_ERROR or "unknown import error",
            )
        else:
            logger.info(
                "[LLM_CACHE] Semantic cache config enabled=%s index=%s top_k=%s distance_threshold=%.6f",
                self._default_settings.semantic_enabled,
                self._default_settings.semantic_index_name,
                self._default_settings.semantic_debug_top_k,
                self._default_settings.semantic_distance_threshold,
            )

    def _resolve_tenant_cache_settings(self, tenant_id: str) -> _TenantCacheSettings:
        """Resolve cache settings from tenant config only (with code defaults)."""
        settings = self._default_settings
        try:
            tenant_config = self._get_tenant_config_repo().get_tenant_config(tenant_id)
        except Exception as exc:
            logger.debug(
                "[LLM_CACHE] Tenant cache config lookup failed for tenant=%s: %s",
                tenant_id,
                exc,
            )
            return settings

        if tenant_config is None:
            return settings

        nested_cache_config = getattr(tenant_config, "llm_cache_config", None)

        def _get_cache_value(field_name: str) -> Any:
            nested_value = getattr(nested_cache_config, field_name, None) if nested_cache_config is not None else None
            if nested_value is not None:
                return nested_value
            return getattr(tenant_config, field_name, None)

        redis_url_value = _get_cache_value("REDIS_URL")
        redis_url = (redis_url_value or "").strip() if redis_url_value is not None else settings.redis_url

        key_prefix_value = _get_cache_value("LLM_CACHE_KEY_PREFIX")
        key_prefix = (
            (key_prefix_value or "").strip()
            if key_prefix_value is not None
            else settings.key_prefix
        )

        semantic_index_value = _get_cache_value("LLM_SEMANTIC_CACHE_INDEX")
        semantic_index_name = (
            (semantic_index_value or "").strip()
            if semantic_index_value is not None
            else settings.semantic_index_name
        )

        distance_threshold_value = _get_cache_value("LLM_SEMANTIC_CACHE_DISTANCE_THRESHOLD")
        semantic_distance_threshold = (
            float(distance_threshold_value)
            if distance_threshold_value is not None
            else settings.semantic_distance_threshold
        )

        min_text_len_value = _get_cache_value("LLM_SEMANTIC_CACHE_MIN_TEXT_LEN")
        semantic_min_text_len = (
            int(min_text_len_value)
            if min_text_len_value is not None
            else settings.semantic_min_text_len
        )

        debug_top_k_value = _get_cache_value("LLM_SEMANTIC_DEBUG_TOP_K")
        semantic_debug_top_k = (
            int(debug_top_k_value)
            if debug_top_k_value is not None
            else settings.semantic_debug_top_k
        )

        rerank_enabled_value = _get_cache_value("LLM_SEMANTIC_RERANK_ENABLED")
        semantic_rerank_enabled = (
            bool(rerank_enabled_value)
            if rerank_enabled_value is not None
            else settings.semantic_rerank_enabled
        )

        rerank_model_value = _get_cache_value("LLM_SEMANTIC_RERANK_MODEL")
        semantic_rerank_model = (
            (rerank_model_value or "").strip()
            if rerank_model_value is not None
            else settings.semantic_rerank_model
        )

        rerank_top_k_value = _get_cache_value("LLM_SEMANTIC_RERANK_TOP_K")
        semantic_rerank_top_k = (
            int(rerank_top_k_value)
            if rerank_top_k_value is not None
            else settings.semantic_rerank_top_k
        )

        rerank_timeout_value = _get_cache_value("LLM_SEMANTIC_RERANK_TIMEOUT_SECONDS")
        semantic_rerank_timeout_seconds = (
            int(rerank_timeout_value)
            if rerank_timeout_value is not None
            else settings.semantic_rerank_timeout_seconds
        )

        timeout_seconds_value = _get_cache_value("LLM_SEMANTIC_EMBEDDING_TIMEOUT_SECONDS")
        embedding_timeout_seconds = (
            int(timeout_seconds_value)
            if timeout_seconds_value is not None
            else settings.embedding_timeout_seconds
        )

        embedding_dims_value = _get_cache_value("LLM_SEMANTIC_EMBEDDING_DIMS")
        embedding_dims = (
            int(embedding_dims_value)
            if embedding_dims_value is not None
            else settings.embedding_dims
        )
        if embedding_dims == 0:
            embedding_dims = None

        embedding_max_chars_value = _get_cache_value("LLM_SEMANTIC_EMBEDDING_MAX_CHARS")
        embedding_max_input_chars = (
            int(embedding_max_chars_value)
            if embedding_max_chars_value is not None
            else settings.embedding_max_input_chars
        )

        ttl_value = _get_cache_value("LLM_CACHE_TTL_SECONDS")
        ttl_seconds = (
            int(ttl_value)
            if ttl_value is not None
            else settings.default_ttl_seconds
        )

        cache_enabled_value = _get_cache_value("LLM_CACHE_ENABLED")
        semantic_enabled_value = _get_cache_value("LLM_SEMANTIC_CACHE_ENABLED")

        return _TenantCacheSettings(
            enabled=(
                bool(cache_enabled_value)
                if cache_enabled_value is not None
                else settings.enabled
            ),
            default_ttl_seconds=ttl_seconds,
            key_prefix=key_prefix or settings.key_prefix,
            redis_url=redis_url or settings.redis_url,
            semantic_enabled=(
                bool(semantic_enabled_value)
                if semantic_enabled_value is not None
                else settings.semantic_enabled
            ),
            semantic_distance_threshold=semantic_distance_threshold,
            semantic_min_text_len=max(1, semantic_min_text_len),
            semantic_index_name=semantic_index_name or settings.semantic_index_name,
            embedding_timeout_seconds=max(1, embedding_timeout_seconds),
            embedding_dims=embedding_dims,
            embedding_max_input_chars=max(1, embedding_max_input_chars),
            semantic_debug_top_k=max(1, semantic_debug_top_k),
            semantic_rerank_enabled=semantic_rerank_enabled,
            semantic_rerank_model=semantic_rerank_model,
            semantic_rerank_top_k=max(1, semantic_rerank_top_k),
            semantic_rerank_timeout_seconds=max(1, semantic_rerank_timeout_seconds),
        )

    def _get_tenant_config_repo(self) -> TenantConfigRepository:
        if self._tenant_config_repo is None:
            self._tenant_config_repo = TenantConfigRepository()
        return self._tenant_config_repo

    def _resolve_tenant_embedding_settings(
        self,
        tenant_id: str,
    ) -> tuple[str, str, str] | None:
        """Return tenant embedding settings; do not fall back to environment values."""
        try:
            tenant_config = self._get_tenant_config_repo().get_tenant_config(tenant_id)
        except Exception as exc:
            logger.debug(
                "[LLM_CACHE] Tenant config lookup failed for tenant=%s: %s",
                tenant_id,
                exc,
            )
            return None

        if tenant_config is None:
            return None

        nested_cache_config = getattr(tenant_config, "llm_cache_config", None)
        proxy_url = (tenant_config.litellm_proxy_url or "").strip()
        api_key = (tenant_config.litellm_api_key or "").strip()
        model_raw = (
            getattr(nested_cache_config, "semantic_cache_embedding_model", None)
            if nested_cache_config is not None
            else None
        )
        if model_raw is None:
            model_raw = tenant_config.semantic_cache_embedding_model
        model = (model_raw or "").strip()
        if not proxy_url or not api_key or not model:
            return None
        return proxy_url, api_key, model

    def _resolve_tenant_litellm_connection(
        self,
        tenant_id: str,
    ) -> tuple[str, str] | None:
        try:
            tenant_config = self._get_tenant_config_repo().get_tenant_config(tenant_id)
        except Exception as exc:
            logger.debug(
                "[LLM_CACHE] Tenant config lookup failed for tenant=%s: %s",
                tenant_id,
                exc,
            )
            return None

        if tenant_config is None:
            return None

        proxy_url = (tenant_config.litellm_proxy_url or "").strip()
        api_key = (tenant_config.litellm_api_key or "").strip()
        if not proxy_url or not api_key:
            return None
        return proxy_url, api_key

    def _select_best_semantic_candidate(
        self,
        tenant_id: str,
        prompt: str,
        candidates: list[dict[str, Any]],
        settings: _TenantCacheSettings,
        payload_type: str,
        variant: str,
    ) -> dict[str, Any] | None:
        if not candidates:
            return None
        if not settings.semantic_rerank_enabled:
            logger.info(
                "[LLM_CACHE][semantic][%s] rerank_skipped tenant=%s variant=%s reason=disabled candidates=%s",
                payload_type,
                tenant_id,
                variant,
                len(candidates),
            )
            return candidates[0]
        if not settings.semantic_rerank_model:
            logger.info(
                "[LLM_CACHE][semantic][%s] rerank_skipped tenant=%s variant=%s reason=missing_model candidates=%s",
                payload_type,
                tenant_id,
                variant,
                len(candidates),
            )
            return candidates[0]

        litellm_connection = self._resolve_tenant_litellm_connection(tenant_id)
        if litellm_connection is None:
            logger.info(
                "[LLM_CACHE][semantic][%s] rerank_skipped tenant=%s variant=%s reason=missing_litellm_connection candidates=%s",
                payload_type,
                tenant_id,
                variant,
                len(candidates),
            )
            return candidates[0]

        proxy_url, api_key = litellm_connection
        rerank_limit = max(1, min(settings.semantic_rerank_top_k, len(candidates)))
        rerank_candidates = candidates[:rerank_limit]
        rerank_texts = [str(item.get("prompt") or "") for item in rerank_candidates]
        rerank_rows = _semantic_candidate_debug_rows(prompt, rerank_candidates, rerank_limit)
        logger.info(
            "[LLM_CACHE][semantic][%s] rerank_start tenant=%s variant=%s enabled=%s model=%s configured_top_k=%s candidate_count=%s rerank_limit=%s",
            payload_type,
            tenant_id,
            variant,
            settings.semantic_rerank_enabled,
            settings.semantic_rerank_model,
            settings.semantic_rerank_top_k,
            len(candidates),
            rerank_limit,
        )
        logger.info(
            "[LLM_CACHE][semantic][%s] rerank_input tenant=%s variant=%s user_query=%s candidates=%s",
            payload_type,
            tenant_id,
            variant,
            _strip_semantic_signatures_for_log(prompt),
            rerank_rows,
        )
        logger.info(
            "[LLM_CACHE][semantic][%s] rerank_candidates_pretty tenant=%s variant=%s\n%s",
            payload_type,
            tenant_id,
            variant,
            _format_candidate_list_pretty(rerank_rows),
        )
        reranker = LiteLLMSemanticReranker(
            model=settings.semantic_rerank_model,
            proxy_url=proxy_url,
            api_key=api_key,
            timeout_seconds=settings.semantic_rerank_timeout_seconds,
        )

        try:
            picked_index = reranker.pick_best_index(prompt, rerank_texts)
            model_response, decision = reranker.get_last_trace()
            logger.info(
                "[LLM_CACHE][semantic][%s] rerank_output tenant=%s variant=%s model_response=%s decision=%s decision_status=%s",
                payload_type,
                tenant_id,
                variant,
                model_response,
                decision,
                "not_matching" if decision == -1 else ("matching" if isinstance(decision, int) else "unknown"),
            )
            if picked_index == -1:
                logger.info(
                    "[LLM_CACHE][semantic][%s] rerank_rejected tenant=%s variant=%s model=%s rerank_top_k=%s reason=no_semantic_match",
                    payload_type,
                    tenant_id,
                    variant,
                    settings.semantic_rerank_model,
                    rerank_limit,
                )
                logger.info(
                    "[LLM_CACHE][semantic][%s] This is matched with this kind of none",
                    payload_type,
                )
                return None
            if picked_index is None:
                logger.info(
                    "[LLM_CACHE][semantic][%s] rerank_fallback tenant=%s variant=%s reason=unparsed_response",
                    payload_type,
                    tenant_id,
                    variant,
                )
                return candidates[0]
            picked = rerank_candidates[picked_index]
            logger.info(
                "[LLM_CACHE][semantic][%s] rerank_selected tenant=%s variant=%s model=%s rerank_top_k=%s selected_index=%s selected_similarity=%.6f",
                payload_type,
                tenant_id,
                variant,
                settings.semantic_rerank_model,
                rerank_limit,
                picked_index,
                _distance_to_similarity(_extract_distance_from_row(picked)) or 0.0,
            )
            logger.info(
                "[LLM_CACHE][semantic][%s] This is matched with this kind of prompt=%s",
                payload_type,
                str(rerank_rows[picked_index].get("prompt") or ""),
            )
            return picked
        except Exception as exc:
            logger.warning(
                "[LLM_CACHE][semantic][%s] rerank_failed tenant=%s variant=%s model=%s error=%s",
                payload_type,
                tenant_id,
                variant,
                settings.semantic_rerank_model,
                exc,
            )
            return candidates[0]

    def _get_vectorizer_for_tenant(
        self,
        tenant_id: str,
        settings: _TenantCacheSettings,
    ) -> LiteLLMTextVectorizer | None:
        resolved = self._resolve_tenant_embedding_settings(tenant_id)
        if resolved is None:
            logger.info(
                "[LLM_CACHE] Semantic cache skipped for tenant=%s due to missing tenant embedding settings (litellm_proxy_url/litellm_api_key/semantic_cache_embedding_model)",
                tenant_id,
            )
            return None

        proxy_url, api_key, model = resolved
        cache_key = (
            proxy_url.rstrip("/"),
            api_key or "",
            model,
            str(settings.embedding_timeout_seconds),
            str(settings.embedding_dims or 0),
            str(settings.embedding_max_input_chars),
        )
        vectorizer = self._vectorizers.get(cache_key)
        if vectorizer is not None:
            return vectorizer

        vectorizer = LiteLLMTextVectorizer(
            model=model,
            proxy_url=proxy_url,
            api_key=api_key,
            timeout_seconds=settings.embedding_timeout_seconds,
            dims=settings.embedding_dims,
            max_input_chars=settings.embedding_max_input_chars,
        )
        self._vectorizers[cache_key] = vectorizer
        return vectorizer

    def _tenant_id_from_cache_key(self, cache_key: str) -> str | None:
        parts = cache_key.rsplit(":", 2)
        if len(parts) != 3:
            return None
        tenant_id = parts[1].strip()
        return tenant_id or None

    def _get_client(self, tenant_id: str | None = None):
        settings = self._resolve_tenant_cache_settings(tenant_id or "")
        if not settings.enabled:
            return None

        cached_client = self._clients.get(settings.redis_url)
        if cached_client is not None:
            return cached_client

        try:
            client = redis.Redis.from_url(  # type: ignore[union-attr]
                settings.redis_url,
                decode_responses=True,
                socket_connect_timeout=1,
                socket_timeout=1,
            )
            client.ping()
            self._clients[settings.redis_url] = client
            logger.info("[LLM_CACHE] Connected to Redis at %s", settings.redis_url)
            return client
        except Exception as exc:
            self._disabled_reason = f"redis unavailable: {exc}"
            logger.warning("[LLM_CACHE] Redis unavailable, caching disabled: %s", exc)
            self._clients.pop(settings.redis_url, None)
            return None

    def _semantic_schema_dict(self, vector_dims: int, index_name: str) -> dict[str, Any]:
        return {
            "index": {
                "name": index_name,
                "prefix": index_name,
                "storage_type": "hash",
            },
            "fields": [
                {"name": "entry_id", "type": "tag"},
                {"name": "tenant_id", "type": "tag"},
                {"name": "variant", "type": "tag"},
                {"name": "payload_type", "type": "tag"},
                {"name": "prompt", "type": "text"},
                {"name": "response", "type": "text"},
                {"name": "metadata", "type": "text"},
                {"name": "inserted_at", "type": "numeric"},
                {"name": "updated_at", "type": "numeric"},
                {
                    "name": "prompt_vector",
                    "type": "vector",
                    "attrs": {
                        "dims": vector_dims,
                        "datatype": "float32",
                        "distance_metric": "cosine",
                        "algorithm": "flat",
                    },
                },
            ],
        }

    def _redis_supports_search(self, tenant_id: str, settings: _TenantCacheSettings) -> bool:
        client = self._get_client(tenant_id)
        if client is None:
            return False

        cached = self._redis_search_supported_urls.get(settings.redis_url)
        if cached is not None:
            return cached
        try:
            client.execute_command("FT._LIST")
            self._redis_search_supported_urls[settings.redis_url] = True
            return True
        except Exception as exc:
            msg = str(exc).lower()
            if "unknown command" in msg and "ft._list" in msg:
                self._disabled_reason = "redisearch unavailable"
                self._redis_search_supported_urls[settings.redis_url] = False
                logger.warning(
                    "[LLM_CACHE] Semantic cache disabled because RediSearch is unavailable: %s",
                    exc,
                )
                return False
            self._redis_search_supported_urls[settings.redis_url] = False
            logger.warning("[LLM_CACHE] Semantic cache capability check failed: %s", exc)
            return False

    def _get_semantic_index(
        self,
        tenant_id: str,
        vectorizer: LiteLLMTextVectorizer,
        settings: _TenantCacheSettings,
    ):
        if not settings.enabled or not settings.semantic_enabled:
            return None

        index_key = (settings.redis_url, settings.semantic_index_name)
        existing = self._semantic_indexes.get(index_key)
        if existing is not None:
            return existing

        if not self._redis_supports_search(tenant_id, settings):
            return None

        try:
            vector_dims = vectorizer.ensure_dims()
            schema = IndexSchema.from_dict(
                self._semantic_schema_dict(vector_dims, settings.semantic_index_name)
            )
            index = SearchIndex(
                schema=schema,
                redis_url=settings.redis_url,
            )
            index.create(overwrite=False, drop=False)
            self._semantic_indexes[index_key] = index
            logger.info(
                "[LLM_CACHE] Semantic index ready name=%s dims=%s redis_url=%s",
                settings.semantic_index_name,
                vector_dims,
                settings.redis_url,
            )
            return index
        except Exception as exc:
            msg = str(exc).lower()
            if "unknown command" in msg and "ft._list" in msg:
                self._disabled_reason = "redisearch unavailable"
            logger.warning("[LLM_CACHE] Failed to initialize semantic SearchIndex: %s", exc)
            return None

    def _semantic_entry_id(
        self,
        tenant_id: str,
        variant: str,
        payload_type: str,
        prompt: str,
    ) -> str:
        raw = f"{tenant_id}|{variant}|{payload_type}|{prompt}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _vector_search(
        self,
        tenant_id: str,
        variant: str,
        payload_type: str,
        prompt: str,
        vectorizer: LiteLLMTextVectorizer,
        settings: _TenantCacheSettings,
    ) -> list[dict[str, Any]]:
        index = self._get_semantic_index(tenant_id, vectorizer, settings)
        if index is None:
            return []

        vector = vectorizer.embed(prompt)
        filter_expression = (
            (Tag("tenant_id") == tenant_id)
            & (Tag("variant") == variant)
            & (Tag("payload_type") == payload_type)
        )

        query = VectorRangeQuery(
            vector=vector,
            vector_field_name="prompt_vector",
            filter_expression=filter_expression,
            distance_threshold=settings.semantic_distance_threshold,
            num_results=max(1, settings.semantic_debug_top_k),
            return_fields=[
                "entry_id",
                "prompt",
                "response",
                "metadata",
                "inserted_at",
                "updated_at",
                "tenant_id",
                "variant",
                "payload_type",
            ],
        )
        return index.query(query)

    def _build_semantic_text(self, request: ChatCompletionRequest) -> str:
        text_parts: list[str] = []
        for msg in request.messages:
            role = (msg.role or "").strip().lower()
            if role not in {"user", "assistant", "system"}:
                continue
            semantic_content = ""
            if isinstance(msg.content, str):
                semantic_content = _semantic_text_with_signature(msg.content)
            elif isinstance(msg.content, list):
                parts: list[str] = []
                for item in msg.content:
                    if isinstance(item, str):
                        parts.append(item)
                    elif isinstance(item, dict):
                        txt = item.get("text")
                        if isinstance(txt, str):
                            parts.append(txt)
                semantic_content = _semantic_text_with_signature(" ".join(parts))
            if semantic_content:
                text_parts.append(f"{role}:{semantic_content}")
        return " | ".join(text_parts)

    def build_cache_key(
        self,
        tenant_id: str,
        request: ChatCompletionRequest,
        variant: str = "completion",
    ) -> str:
        settings = self._resolve_tenant_cache_settings(tenant_id)
        last_user_content = ""
        for msg in reversed(request.messages):
            if msg.role == "user":
                last_user_content = _semantic_content_signature(msg.content)
                break

        payload = {
            "variant": variant,
            "model": request.model,
            "messages": [_normalize_message_for_cache(m) for m in request.messages],
            "documents": (
                [_normalize_document_for_cache(d) for d in request.documents]
                if request.documents
                else []
            ),
            "last_user_content": last_user_content,
            "temperature": request.temperature,
            "top_p": request.top_p,
            "n": request.n,
            "stop": request.stop,
            "max_tokens": request.max_tokens,
            "presence_penalty": request.presence_penalty,
            "frequency_penalty": request.frequency_penalty,
            "user": request.user,
            "agentic_mode": request.agentic_mode,
            "planning_mode": request.planning_mode,
            "journey_builder_mode": request.journey_builder_mode,
            "ask_mode": request.ask_mode,
            "itsm_mode": request.itsm_mode,
            "workflow_ask_mode": request.workflow_ask_mode,
            "workflow_journey_id": request.workflow_journey_id,
            "active_skill": request.active_skill,
        }
        normalized = _normalize_value(payload)
        canonical = json.dumps(normalized, sort_keys=True, separators=(",", ":"))
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        return f"{settings.key_prefix}:{tenant_id}:{digest}"

    async def get(self, cache_key: str) -> ChatCompletionResponse | None:
        return await asyncio.to_thread(self._get_sync, cache_key)

    def _get_sync(self, cache_key: str) -> ChatCompletionResponse | None:
        tenant_id = self._tenant_id_from_cache_key(cache_key)
        client = self._get_client(tenant_id)
        if client is None:
            return None

        try:
            raw = client.get(cache_key)
            if not raw:
                return None
            return ChatCompletionResponse.model_validate_json(raw)
        except Exception as exc:
            logger.warning("[LLM_CACHE] GET failed for key=%s: %s", cache_key, exc)
            return None

    async def set(
        self,
        cache_key: str,
        response: ChatCompletionResponse,
        ttl_seconds: int | None = None,
    ) -> bool:
        return await asyncio.to_thread(
            self._set_sync,
            cache_key,
            response,
            ttl_seconds,
        )

    def _set_sync(
        self,
        cache_key: str,
        response: ChatCompletionResponse,
        ttl_seconds: int | None = None,
    ) -> bool:
        tenant_id = self._tenant_id_from_cache_key(cache_key)
        client = self._get_client(tenant_id)
        if client is None:
            return False

        settings = self._resolve_tenant_cache_settings(tenant_id or "")
        ttl = ttl_seconds if ttl_seconds is not None else settings.default_ttl_seconds
        if ttl <= 0:
            return False

        try:
            payload = response.model_dump_json()
            client.setex(cache_key, ttl, payload)
            return True
        except Exception as exc:
            logger.warning("[LLM_CACHE] SET failed for key=%s: %s", cache_key, exc)
            return False

    async def get_semantic_completion(
        self,
        tenant_id: str,
        request: ChatCompletionRequest,
        variant: str = "completion",
    ) -> tuple[ChatCompletionResponse | None, float]:
        result = await asyncio.to_thread(
            self._get_semantic_completion_sync,
            tenant_id,
            request,
            variant,
        )
        return result

    def _get_semantic_completion_sync(
        self,
        tenant_id: str,
        request: ChatCompletionRequest,
        variant: str,
    ) -> tuple[ChatCompletionResponse | None, float]:
        settings = self._resolve_tenant_cache_settings(tenant_id)
        vectorizer = self._get_vectorizer_for_tenant(tenant_id, settings)
        if vectorizer is None:
            return None, 0.0
        index = self._get_semantic_index(tenant_id, vectorizer, settings)
        if index is None:
            logger.info(
                "[LLM_CACHE][semantic][completion] lookup_skipped tenant=%s variant=%s reason=cache_unavailable enabled=%s semantic_enabled=%s",
                tenant_id,
                variant,
                settings.enabled,
                settings.semantic_enabled,
            )
            return None, 0.0

        prompt = self._build_semantic_text(request)
        if not prompt or len(prompt) < settings.semantic_min_text_len:
            logger.info(
                "[LLM_CACHE][semantic][completion] lookup_skipped tenant=%s variant=%s reason=prompt_too_short prompt_chars=%s min_chars=%s",
                tenant_id,
                variant,
                len(prompt or ""),
                settings.semantic_min_text_len,
            )
            return None, 0.0

        logger.info(
            "[LLM_CACHE][semantic][completion] lookup tenant=%s variant=%s prompt_chars=%s top_k=%s distance_threshold=%.6f rerank_enabled=%s rerank_model=%s rerank_top_k=%s",
            tenant_id,
            variant,
            len(prompt),
            max(1, settings.semantic_debug_top_k),
            settings.semantic_distance_threshold,
            settings.semantic_rerank_enabled,
            settings.semantic_rerank_model or "",
            settings.semantic_rerank_top_k,
        )

        try:
            _ = index
            results = self._vector_search(
                tenant_id=tenant_id,
                variant=variant,
                payload_type="completion",
                prompt=prompt,
                vectorizer=vectorizer,
                settings=settings,
            )
        except Exception as exc:
            logger.warning(
                "[LLM_CACHE][semantic][completion] lookup_failed tenant=%s variant=%s error=%s",
                tenant_id,
                variant,
                exc,
            )
            return None, 0.0
        if not results:
            logger.info(
                "[LLM_CACHE][semantic][completion] no_candidates tenant=%s variant=%s",
                tenant_id,
                variant,
            )
            return None, 0.0

        logger.info(
            "[LLM_CACHE][semantic][completion] candidates_found tenant=%s variant=%s count=%s",
            tenant_id,
            variant,
            len(results),
        )

        retrieval_rows = _semantic_candidate_debug_rows(prompt, results, len(results))
        logger.info(
            "[LLM_CACHE][semantic][completion] retrieval_list tenant=%s variant=%s candidates=%s",
            tenant_id,
            variant,
            retrieval_rows,
        )
        logger.info(
            "[LLM_CACHE][semantic][completion] retrieval_list_pretty tenant=%s variant=%s\n%s",
            tenant_id,
            variant,
            _format_candidate_list_pretty(retrieval_rows),
        )

        if settings.semantic_debug_top_k > 0:
            debug_rows = []
            for row in results[: settings.semantic_debug_top_k]:
                distance = _extract_distance_from_row(row)
                if distance is not None:
                    similarity = max(0.0, 1.0 - distance)
                    debug_rows.append(
                        {
                            "distance": round(distance, 6),
                            "similarity": round(similarity, 6),
                        }
                    )
            if debug_rows:
                logger.info(
                    "[LLM_CACHE][semantic][completion] top_retrievals tenant=%s variant=%s results=%s",
                    tenant_id,
                    variant,
                    debug_rows,
                )

        compatible_results = [
            row
            for row in results
            if _phase_step_compatible(prompt, str(row.get("prompt") or ""))
            and _migration_direction_compatible(prompt, str(row.get("prompt") or ""))
        ]
        if not compatible_results:
            logger.info(
                "[LLM_CACHE][semantic][completion] phase_step_mismatch tenant=%s variant=%s candidates=%s",
                tenant_id,
                variant,
                len(results),
            )
            return None, 0.0

        item = self._select_best_semantic_candidate(
            tenant_id=tenant_id,
            prompt=prompt,
            candidates=compatible_results,
            settings=settings,
            payload_type="completion",
            variant=variant,
        )
        if item is None:
            return None, 0.0

        selected_summary = _match_prompt_and_kind(retrieval_rows, str(item.get("entry_id") or ""))
        if selected_summary is not None:
            selected_prompt, selected_kind = selected_summary
            logger.info(
                "[LLM_CACHE][semantic][completion] retrieval_match_summary tenant=%s variant=%s this_is_matched_with_prompt=%s kind=%s",
                tenant_id,
                variant,
                selected_prompt,
                selected_kind,
            )
            logger.info(
                "[LLM_CACHE][semantic][completion] This is matched with this kind of prompt=%s",
                selected_prompt,
            )
        response_raw = item.get("response")
        if not response_raw:
            return None, 0.0

        score = 0.0
        try:
            maybe_similarity = _distance_to_similarity(_extract_distance_from_row(item))
            if maybe_similarity is not None:
                score = maybe_similarity
        except Exception:
            score = 0.0

        try:
            return ChatCompletionResponse.model_validate_json(str(response_raw)), score
        except Exception:
            return None, 0.0

    async def store_semantic_completion(
        self,
        tenant_id: str,
        request: ChatCompletionRequest,
        response: ChatCompletionResponse,
        variant: str = "completion",
        ttl_seconds: int | None = None,
    ) -> bool:
        return await asyncio.to_thread(
            self._store_semantic_completion_sync,
            tenant_id,
            request,
            response,
            variant,
            ttl_seconds,
        )

    def _store_semantic_completion_sync(
        self,
        tenant_id: str,
        request: ChatCompletionRequest,
        response: ChatCompletionResponse,
        variant: str,
        ttl_seconds: int | None,
    ) -> bool:
        settings = self._resolve_tenant_cache_settings(tenant_id)
        vectorizer = self._get_vectorizer_for_tenant(tenant_id, settings)
        if vectorizer is None:
            return False
        index = self._get_semantic_index(tenant_id, vectorizer, settings)
        if index is None:
            logger.info(
                "[LLM_CACHE][semantic][completion] store_skipped tenant=%s variant=%s reason=cache_unavailable",
                tenant_id,
                variant,
            )
            return False

        prompt = self._build_semantic_text(request)
        if not prompt or len(prompt) < settings.semantic_min_text_len:
            logger.info(
                "[LLM_CACHE][semantic][completion] store_skipped tenant=%s variant=%s reason=prompt_too_short prompt_chars=%s min_chars=%s",
                tenant_id,
                variant,
                len(prompt or ""),
                settings.semantic_min_text_len,
            )
            return False

        try:
            ttl = ttl_seconds if ttl_seconds is not None else settings.default_ttl_seconds
            now = int(time.time())
            vector = vectorizer.embed(prompt)
            vector_bytes = _vector_to_redis_bytes(vector)
            preview_len = min(8, len(vector))
            logger.debug(
                "[LLM_CACHE][semantic][completion] storing_embedding tenant=%s variant=%s dims=%s bytes=%s preview=%s",
                tenant_id,
                variant,
                len(vector),
                len(vector_bytes),
                vector[:preview_len],
            )
            entry = {
                "entry_id": self._semantic_entry_id(
                    tenant_id=tenant_id,
                    variant=variant,
                    payload_type="completion",
                    prompt=prompt,
                ),
                "tenant_id": tenant_id,
                "variant": variant,
                "payload_type": "completion",
                "prompt": prompt,
                "response": response.model_dump_json(),
                "metadata": json.dumps({"type": "chat_completion"}),
                "inserted_at": now,
                "updated_at": now,
                "prompt_vector": vector_bytes,
            }
            index.load([entry], id_field="entry_id", ttl=ttl if ttl > 0 else None)
            logger.info(
                "[LLM_CACHE][semantic][completion] stored tenant=%s variant=%s prompt_chars=%s ttl=%s",
                tenant_id,
                variant,
                len(prompt),
                ttl,
            )
            return True
        except Exception as exc:
            logger.debug("[LLM_CACHE] Failed storing semantic completion entry: %s", exc)
            return False

    async def get_semantic_stream(
        self,
        tenant_id: str,
        request: ChatCompletionRequest,
        variant: str = "stream",
    ) -> tuple[str | None, float]:
        return await asyncio.to_thread(
            self._get_semantic_stream_sync,
            tenant_id,
            request,
            variant,
        )

    def _get_semantic_stream_sync(
        self,
        tenant_id: str,
        request: ChatCompletionRequest,
        variant: str,
    ) -> tuple[str | None, float]:
        settings = self._resolve_tenant_cache_settings(tenant_id)
        vectorizer = self._get_vectorizer_for_tenant(tenant_id, settings)
        if vectorizer is None:
            return None, 0.0
        index = self._get_semantic_index(tenant_id, vectorizer, settings)
        if index is None:
            logger.info(
                "[LLM_CACHE][semantic][stream] lookup_skipped tenant=%s variant=%s reason=cache_unavailable enabled=%s semantic_enabled=%s",
                tenant_id,
                variant,
                settings.enabled,
                settings.semantic_enabled,
            )
            return None, 0.0

        prompt = self._build_semantic_text(request)
        if not prompt or len(prompt) < settings.semantic_min_text_len:
            logger.info(
                "[LLM_CACHE][semantic][stream] lookup_skipped tenant=%s variant=%s reason=prompt_too_short prompt_chars=%s min_chars=%s",
                tenant_id,
                variant,
                len(prompt or ""),
                settings.semantic_min_text_len,
            )
            return None, 0.0

        logger.info(
            "[LLM_CACHE][semantic][stream] lookup tenant=%s variant=%s prompt_chars=%s top_k=%s distance_threshold=%.6f rerank_enabled=%s rerank_model=%s rerank_top_k=%s",
            tenant_id,
            variant,
            len(prompt),
            max(1, settings.semantic_debug_top_k),
            settings.semantic_distance_threshold,
            settings.semantic_rerank_enabled,
            settings.semantic_rerank_model or "",
            settings.semantic_rerank_top_k,
        )

        try:
            _ = index
            results = self._vector_search(
                tenant_id=tenant_id,
                variant=variant,
                payload_type="stream",
                prompt=prompt,
                vectorizer=vectorizer,
                settings=settings,
            )
        except Exception as exc:
            logger.warning(
                "[LLM_CACHE][semantic][stream] lookup_failed tenant=%s variant=%s error=%s",
                tenant_id,
                variant,
                exc,
            )
            return None, 0.0
        if not results:
            logger.info(
                "[LLM_CACHE][semantic][stream] no_candidates tenant=%s variant=%s",
                tenant_id,
                variant,
            )
            return None, 0.0

        logger.info(
            "[LLM_CACHE][semantic][stream] candidates_found tenant=%s variant=%s count=%s",
            tenant_id,
            variant,
            len(results),
        )

        retrieval_rows = _semantic_candidate_debug_rows(prompt, results, len(results))
        logger.info(
            "[LLM_CACHE][semantic][stream] retrieval_list tenant=%s variant=%s candidates=%s",
            tenant_id,
            variant,
            retrieval_rows,
        )
        logger.info(
            "[LLM_CACHE][semantic][stream] retrieval_list_pretty tenant=%s variant=%s\n%s",
            tenant_id,
            variant,
            _format_candidate_list_pretty(retrieval_rows),
        )

        if settings.semantic_debug_top_k > 0:
            debug_rows = []
            for row in results[: settings.semantic_debug_top_k]:
                distance = _extract_distance_from_row(row)
                if distance is not None:
                    similarity = max(0.0, 1.0 - distance)
                    debug_rows.append(
                        {
                            "distance": round(distance, 6),
                            "similarity": round(similarity, 6),
                        }
                    )
            if debug_rows:
                logger.info(
                    "[LLM_CACHE][semantic][stream] top_retrievals tenant=%s variant=%s results=%s",
                    tenant_id,
                    variant,
                    debug_rows,
                )

        compatible_results = [
            row
            for row in results
            if _phase_step_compatible(prompt, str(row.get("prompt") or ""))
            and _migration_direction_compatible(prompt, str(row.get("prompt") or ""))
        ]
        if not compatible_results:
            logger.info(
                "[LLM_CACHE][semantic][stream] phase_step_mismatch tenant=%s variant=%s candidates=%s",
                tenant_id,
                variant,
                len(results),
            )
            return None, 0.0

        item = self._select_best_semantic_candidate(
            tenant_id=tenant_id,
            prompt=prompt,
            candidates=compatible_results,
            settings=settings,
            payload_type="stream",
            variant=variant,
        )
        if item is None:
            return None, 0.0

        selected_summary = _match_prompt_and_kind(retrieval_rows, str(item.get("entry_id") or ""))
        if selected_summary is not None:
            selected_prompt, selected_kind = selected_summary
            logger.info(
                "[LLM_CACHE][semantic][stream] retrieval_match_summary tenant=%s variant=%s this_is_matched_with_prompt=%s kind=%s",
                tenant_id,
                variant,
                selected_prompt,
                selected_kind,
            )
            logger.info(
                "[LLM_CACHE][semantic][stream] This is matched with this kind of prompt=%s",
                selected_prompt,
            )
        stream_payload = item.get("response")
        if stream_payload is None:
            return None, 0.0

        score = 0.0
        try:
            maybe_similarity = _distance_to_similarity(_extract_distance_from_row(item))
            if maybe_similarity is not None:
                score = maybe_similarity
        except Exception:
            score = 0.0

        return str(stream_payload), score

    async def store_semantic_stream(
        self,
        tenant_id: str,
        request: ChatCompletionRequest,
        payload: str,
        variant: str = "stream",
        ttl_seconds: int | None = None,
    ) -> bool:
        return await asyncio.to_thread(
            self._store_semantic_stream_sync,
            tenant_id,
            request,
            payload,
            variant,
            ttl_seconds,
        )

    def _store_semantic_stream_sync(
        self,
        tenant_id: str,
        request: ChatCompletionRequest,
        payload: str,
        variant: str,
        ttl_seconds: int | None,
    ) -> bool:
        settings = self._resolve_tenant_cache_settings(tenant_id)
        vectorizer = self._get_vectorizer_for_tenant(tenant_id, settings)
        if vectorizer is None:
            return False
        index = self._get_semantic_index(tenant_id, vectorizer, settings)
        if index is None:
            logger.info(
                "[LLM_CACHE][semantic][stream] store_skipped tenant=%s variant=%s reason=cache_unavailable",
                tenant_id,
                variant,
            )
            return False

        prompt = self._build_semantic_text(request)
        if not prompt or len(prompt) < settings.semantic_min_text_len:
            logger.info(
                "[LLM_CACHE][semantic][stream] store_skipped tenant=%s variant=%s reason=prompt_too_short prompt_chars=%s min_chars=%s",
                tenant_id,
                variant,
                len(prompt or ""),
                settings.semantic_min_text_len,
            )
            return False

        try:
            ttl = ttl_seconds if ttl_seconds is not None else settings.default_ttl_seconds
            now = int(time.time())
            vector = vectorizer.embed(prompt)
            vector_bytes = _vector_to_redis_bytes(vector)
            preview_len = min(8, len(vector))
            logger.debug(
                "[LLM_CACHE][semantic][stream] storing_embedding tenant=%s variant=%s dims=%s bytes=%s preview=%s",
                tenant_id,
                variant,
                len(vector),
                len(vector_bytes),
                vector[:preview_len],
            )
            entry = {
                "entry_id": self._semantic_entry_id(
                    tenant_id=tenant_id,
                    variant=variant,
                    payload_type="stream",
                    prompt=prompt,
                ),
                "tenant_id": tenant_id,
                "variant": variant,
                "payload_type": "stream",
                "prompt": prompt,
                "response": payload,
                "metadata": json.dumps({"type": "chat_stream"}),
                "inserted_at": now,
                "updated_at": now,
                "prompt_vector": vector_bytes,
            }
            index.load([entry], id_field="entry_id", ttl=ttl if ttl > 0 else None)
            logger.info(
                "[LLM_CACHE][semantic][stream] stored tenant=%s variant=%s prompt_chars=%s ttl=%s payload_chars=%s",
                tenant_id,
                variant,
                len(prompt),
                ttl,
                len(payload),
            )
            return True
        except Exception as exc:
            logger.debug("[LLM_CACHE] Failed storing semantic stream entry: %s", exc)
            return False

    async def invalidate_key(self, cache_key: str) -> int:
        return await asyncio.to_thread(self._invalidate_key_sync, cache_key)

    async def get_text(self, cache_key: str) -> str | None:
        return await asyncio.to_thread(self._get_text_sync, cache_key)

    def _get_text_sync(self, cache_key: str) -> str | None:
        tenant_id = self._tenant_id_from_cache_key(cache_key)
        client = self._get_client(tenant_id)
        if client is None:
            return None
        try:
            raw = client.get(cache_key)
            if raw is None:
                return None
            return str(raw)
        except Exception as exc:
            logger.warning("[LLM_CACHE] GET_TEXT failed for key=%s: %s", cache_key, exc)
            return None

    async def set_text(
        self,
        cache_key: str,
        payload: str,
        ttl_seconds: int | None = None,
    ) -> bool:
        return await asyncio.to_thread(
            self._set_text_sync,
            cache_key,
            payload,
            ttl_seconds,
        )

    def _set_text_sync(
        self,
        cache_key: str,
        payload: str,
        ttl_seconds: int | None = None,
    ) -> bool:
        tenant_id = self._tenant_id_from_cache_key(cache_key)
        client = self._get_client(tenant_id)
        if client is None:
            return False

        settings = self._resolve_tenant_cache_settings(tenant_id or "")
        ttl = ttl_seconds if ttl_seconds is not None else settings.default_ttl_seconds
        if ttl <= 0:
            return False

        try:
            client.setex(cache_key, ttl, payload)
            return True
        except Exception as exc:
            logger.warning("[LLM_CACHE] SET_TEXT failed for key=%s: %s", cache_key, exc)
            return False

    def _invalidate_key_sync(self, cache_key: str) -> int:
        tenant_id = self._tenant_id_from_cache_key(cache_key)
        client = self._get_client(tenant_id)
        if client is None:
            return 0
        try:
            return int(client.delete(cache_key))
        except Exception as exc:
            logger.warning(
                "[LLM_CACHE] Invalidate key failed for key=%s: %s", cache_key, exc
            )
            return 0

    async def invalidate_tenant(self, tenant_id: str) -> int:
        return await asyncio.to_thread(self._invalidate_tenant_sync, tenant_id)

    def _invalidate_tenant_sync(self, tenant_id: str) -> int:
        settings = self._resolve_tenant_cache_settings(tenant_id)
        client = self._get_client(tenant_id)
        if client is None:
            return 0

        patterns = [
            f"{settings.key_prefix}:{tenant_id}:*",
            f"{settings.semantic_index_name}:*",
        ]
        deleted = 0

        try:
            for pattern in patterns:
                cursor = 0
                while True:
                    cursor, keys = client.scan(cursor=cursor, match=pattern, count=200)
                    if not keys:
                        if cursor == 0:
                            break
                        continue
                    if pattern.endswith(f"{settings.semantic_index_name}:*"):
                        for key in keys:
                            try:
                                row = client.hgetall(key)
                                if row.get("tenant_id") == tenant_id:
                                    deleted += int(client.delete(key))
                            except Exception:
                                continue
                    else:
                        deleted += int(client.delete(*keys))
                    if cursor == 0:
                        break
            return deleted
        except Exception as exc:
            logger.warning(
                "[LLM_CACHE] Invalidate tenant failed for tenant=%s: %s",
                tenant_id,
                exc,
            )
            return deleted

    def get_ttl_seconds(self) -> int:
        return self.default_ttl_seconds

    def close(self) -> None:
        for redis_url, client in list(self._clients.items()):
            try:
                client.close()
            except Exception:
                pass
            self._clients.pop(redis_url, None)


_llm_cache_service: RedisLlmCacheService | None = None


def get_llm_cache_service() -> RedisLlmCacheService:
    global _llm_cache_service
    if _llm_cache_service is None:
        _llm_cache_service = RedisLlmCacheService()
    return _llm_cache_service

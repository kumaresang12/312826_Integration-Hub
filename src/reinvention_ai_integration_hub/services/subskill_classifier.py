"""Dynamic subskill classifier for Ask Mode.

The classifier inspects the user's latest message and decides whether a
domain-specific subskill from ``skills/subskills/`` should be loaded on
top of the unified base ask-mode skill (``ask_mode.md``).

Design notes
------------
* **Configuration-driven.** Behaviour (confidence threshold, timeout, model,
  composition format, per-base-skill allow/deny, fast-path settings) lives
  entirely in ``skills/subskills/_config.json``. The classifier itself
  has no domain knowledge — it reads metadata from each subskill file's
  YAML front-matter and forwards the catalog to the LLM.
* **Three-layer off switch (first hit wins):**
  1. Env var ``ENABLE_DYNAMIC_SUBSKILLS=false`` — caller short-circuits
     before instantiating this class.
  2. ``_config.json.enabled = false`` — handled inside ``classify``.
  3. ``_config.json.per_base_skill.<base>.enabled = false`` — also
     handled inside ``classify``.
  Any of these returning ``None`` causes the caller to leave the base
  skill untouched.
* **Fast path.** Triggers from each subskill's front-matter form a keyword
  match. When the user prompt contains ``min_trigger_matches`` tokens
  from a single subskill, the LLM call is skipped entirely.
* **Fail-safe.** The classifier never raises. Any timeout, malformed JSON
  response, network error, or LLM hallucination yields ``None`` and the
  base skill is used unchanged.
* **mtime-aware caching.** ``_config.json``, ``_classifier_prompt.md``,
  and every subskill ``.md`` are reloaded automatically on the next
  request whenever they change on disk — no server restart required.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
from pathlib import Path
from typing import Any, Optional

import requests

from reinvention_ai_integration_hub.helpers.claude_skill_loader import (
    ClaudeSkillLoader,
    parse_front_matter,
)
from core.mcp_connector import ensure_user, litellm_headers

logger = logging.getLogger(__name__)


# Sentinel used in _config.json to mark a value that should be read from
# an environment variable at load time (e.g. ``"model": "${SUMMARIZATION_MODEL}"``).
_ENV_REF_RE = re.compile(r"^\$\{(?P<name>[A-Z_][A-Z0-9_]*)\}$")


def _resolve_env_refs(value: Any) -> Any:
    """Replace ``"${VAR}"`` strings with the value of the matching env var.

    Applied recursively to mappings and sequences so nested config can use
    the same syntax. Anything that isn't a string-shaped env reference is
    returned unchanged.
    """
    if isinstance(value, str):
        match = _ENV_REF_RE.match(value)
        if match:
            return os.getenv(match.group("name"), "")
        return value
    if isinstance(value, list):
        return [_resolve_env_refs(item) for item in value]
    if isinstance(value, dict):
        return {k: _resolve_env_refs(v) for k, v in value.items()}
    return value


class SubskillClassifier:
    """Decide which subskill (if any) applies to a given user prompt."""

    # Single shared instance to keep mtime caches warm across requests.
    _shared: "SubskillClassifier | None" = None

    def __init__(self, subskills_dir: Optional[Path] = None) -> None:
        if subskills_dir is None:
            current_file = Path(__file__).resolve()
            project_root = current_file.parents[3]
            subskills_dir = project_root / "skills" / "subskills"
        self._dir = Path(subskills_dir)
        self._config_path = self._dir / "_config.json"
        self._prompt_path = self._dir / "_classifier_prompt.md"

        self._config: dict[str, Any] = {}
        self._classifier_prompt: str = ""
        # Each catalog entry: {"name", "description", "triggers", "mtime"}
        self._catalog: list[dict[str, Any]] = []

        # mtime tracking — reload only when something on disk changes.
        self._mtimes: dict[str, int] = {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @classmethod
    def shared(cls) -> "SubskillClassifier":
        """Return a process-wide singleton so caches are reused."""
        if cls._shared is None:
            cls._shared = cls()
        return cls._shared

    async def classify(
        self,
        user_prompt: str,
        base_skill: Optional[str] = None,
        tenant_config: Optional[Any] = None,
        user_id: str | None = None,
    ) -> Optional[str]:
        """Return the chosen subskill name, or ``None`` if no subskill applies.

        Never raises. The caller treats ``None`` as "use the base skill
        only" — no further error handling is required.
        """
        if not user_prompt or not user_prompt.strip():
            return None

        try:
            self._reload_if_stale()
        except Exception as load_err:  # noqa: BLE001
            logger.warning(
                "[subskill] Failed to load classifier config (%s); skipping",
                load_err,
            )
            return None

        if not self._config.get("enabled", True):
            logger.info("[subskill] disabled in _config.json — base skill only")
            return None

        # Per-base-skill enable / allow / deny filtering
        candidates = self._candidates_for_base(base_skill)
        if not candidates:
            logger.info(
                "[subskill] no subskills eligible for base='%s' — base skill only",
                base_skill,
            )
            return None

        # Fast path: trigger-keyword match
        fast = self._fast_path_match(user_prompt, candidates)
        if fast is not None:
            logger.info(
                "[subskill] fast-path matched '%s' for base='%s' (LLM skipped)",
                fast,
                base_skill,
            )
            return fast

        # LLM classifier
        chosen = await self._classify_via_llm(
            user_prompt, candidates, tenant_config, user_id=user_id
        )
        if chosen is None:
            logger.info(
                "[subskill] classifier returned none / low-confidence — base skill only"
            )
            return None

        if chosen not in {c["name"] for c in candidates}:
            logger.info(
                "[subskill] classifier suggested '%s' which is not in the allowed catalog for base='%s' — ignoring",
                chosen,
                base_skill,
            )
            return None

        logger.info(
            "[subskill] classifier chose '%s' for base='%s'",
            chosen,
            base_skill,
        )
        return chosen

    def compose(self, base_content: str, subskill_name: str) -> str:
        """Append the subskill body to *base_content* using the composition
        format declared in ``_config.json``.

        Returns *base_content* unchanged when the subskill cannot be loaded,
        so a missing/renamed file degrades gracefully.
        """
        try:
            subskill_body = ClaudeSkillLoader.load_subskill(subskill_name)
        except FileNotFoundError as miss:
            logger.warning(
                "[subskill] cannot compose — subskill file missing: %s", miss
            )
            return base_content

        comp = self._config.get("composition", {}) or {}
        separator = comp.get("separator", "\n\n---\n\n")
        header_template = comp.get(
            "header_template", "## Active Subskill: {name}\n\n"
        )
        guardrail = comp.get("guardrail_reaffirm", "")

        block_parts = [
            separator,
            header_template.format(name=subskill_name),
            subskill_body.strip(),
        ]
        if guardrail:
            block_parts.extend([separator, guardrail])

        position = comp.get("position", "append")
        if position == "prepend":
            return "".join(block_parts) + "\n\n" + base_content
        # default: append
        return base_content + "".join(block_parts)

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _reload_if_stale(self) -> None:
        """Reload config / prompt / catalog only when something changed
        on disk. Cheap to call on every request.
        """
        if not self._dir.exists():
            # First-time empty state — keep config/prompt empty and the
            # classifier becomes a no-op.
            self._config = {"enabled": False}
            self._classifier_prompt = ""
            self._catalog = []
            return

        changed = False

        for path in (self._config_path, self._prompt_path):
            if not path.exists():
                continue
            mtime = path.stat().st_mtime_ns
            if self._mtimes.get(str(path)) != mtime:
                self._mtimes[str(path)] = mtime
                changed = True

        # Catalog files
        current_catalog_files = sorted(
            f for f in self._dir.glob("*.md") if not f.name.startswith("_")
        )
        catalog_signature: dict[str, int] = {}
        for f in current_catalog_files:
            try:
                catalog_signature[str(f)] = f.stat().st_mtime_ns
            except OSError:
                continue
        # Detect added/removed/edited files by comparing the signature
        # against any cached mtimes for catalog files.
        cached_catalog_keys = {
            k for k in self._mtimes if k.endswith(".md") and "subskills" in k
            and not Path(k).name.startswith("_")
        }
        if (
            set(catalog_signature.keys()) != cached_catalog_keys
            or any(
                self._mtimes.get(k) != v for k, v in catalog_signature.items()
            )
        ):
            changed = True
            # Refresh stored mtimes for catalog entries
            for k in list(self._mtimes.keys()):
                if (
                    k.endswith(".md")
                    and "subskills" in k
                    and not Path(k).name.startswith("_")
                ):
                    self._mtimes.pop(k, None)
            self._mtimes.update(catalog_signature)

        if not changed and self._config and self._catalog is not None:
            return  # Nothing to do.

        # ---- Reload config ----
        if self._config_path.exists():
            try:
                raw = json.loads(self._config_path.read_text(encoding="utf-8"))
                # Strip _comment keys for cleanliness
                cleaned = {k: v for k, v in raw.items() if not k.startswith("_")}
                self._config = _resolve_env_refs(cleaned)
                logger.info(
                    "[subskill] reloaded config (enabled=%s, threshold=%s, timeout=%ss)",
                    self._config.get("enabled"),
                    self._config.get("confidence_threshold"),
                    self._config.get("timeout_seconds"),
                )
            except json.JSONDecodeError as exc:
                logger.error(
                    "[subskill] _config.json is malformed (%s) — disabling classifier",
                    exc,
                )
                self._config = {"enabled": False}
        else:
            logger.info(
                "[subskill] _config.json not found in %s — disabling classifier",
                self._dir,
            )
            self._config = {"enabled": False}

        # ---- Reload classifier prompt ----
        if self._prompt_path.exists():
            self._classifier_prompt = self._prompt_path.read_text(encoding="utf-8")
        else:
            self._classifier_prompt = ""

        # ---- Rebuild catalog ----
        # A subskill is recognised only when its file declares an explicit
        # ``name:`` (and ``description:``) in front-matter. Files such as
        # ``README.md`` that lack front-matter are skipped so they cannot
        # accidentally pollute the classifier catalog.
        self._catalog = []
        for f in current_catalog_files:
            try:
                raw = f.read_text(encoding="utf-8")
                meta, _ = parse_front_matter(raw)
                name = str(meta.get("name") or "").strip()
                description = str(meta.get("description") or "").strip()
                if not name or not description:
                    logger.debug(
                        "[subskill] Skipping %s — missing 'name' or "
                        "'description' in front-matter",
                        f.name,
                    )
                    continue
                if name != f.stem:
                    logger.warning(
                        "[subskill] file '%s' declares name='%s' which does "
                        "not match the file stem; using the front-matter name",
                        f.name,
                        name,
                    )
                triggers = meta.get("triggers") or []
                if isinstance(triggers, str):
                    triggers = [
                        t.strip() for t in triggers.split(",") if t.strip()
                    ]
                self._catalog.append(
                    {
                        "name": name,
                        "description": description,
                        "triggers": [str(t).lower() for t in triggers],
                    }
                )
            except Exception as parse_err:  # noqa: BLE001
                logger.warning(
                    "[subskill] Failed to parse subskill file %s: %s",
                    f,
                    parse_err,
                )

        logger.info(
            "[subskill] catalog rebuilt — %d subskill(s) discovered: %s",
            len(self._catalog),
            [c["name"] for c in self._catalog],
        )

    def _candidates_for_base(
        self, base_skill: Optional[str]
    ) -> list[dict[str, Any]]:
        """Filter the catalog by per-base-skill allow/deny rules."""
        per_base = (self._config.get("per_base_skill") or {})
        if not base_skill or base_skill not in per_base:
            return list(self._catalog)

        rule = per_base[base_skill] or {}
        if rule.get("enabled", True) is False:
            return []

        allow = set(rule.get("allow") or [])
        deny = set(rule.get("deny") or [])

        if allow:
            candidates = [c for c in self._catalog if c["name"] in allow]
        else:
            candidates = list(self._catalog)

        if deny:
            candidates = [c for c in candidates if c["name"] not in deny]

        return candidates

    def _fast_path_match(
        self, user_prompt: str, candidates: list[dict[str, Any]]
    ) -> Optional[str]:
        """Trigger-based fast path — return a subskill name when the prompt
        contains at least ``min_trigger_matches`` tokens for a single
        subskill. When multiple subskills tie, returns None and lets the
        LLM decide.
        """
        fp_conf = self._config.get("fast_path") or {}
        if not fp_conf.get("enabled", True):
            return None
        min_matches = int(fp_conf.get("min_trigger_matches", 2))

        prompt_lower = user_prompt.lower()
        scores: dict[str, int] = {}
        for c in candidates:
            triggers = c.get("triggers") or []
            hits = sum(1 for t in triggers if t and t in prompt_lower)
            if hits >= min_matches:
                scores[c["name"]] = hits

        if not scores:
            return None

        # Pick a clear winner only — if two subskills tie at the top
        # we let the LLM resolve it.
        ordered = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
        if len(ordered) == 1 or ordered[0][1] > ordered[1][1]:
            return ordered[0][0]
        return None

    async def _classify_via_llm(
        self,
        user_prompt: str,
        candidates: list[dict[str, Any]],
        tenant_config: Optional[Any],
        user_id: str | None = None,
    ) -> Optional[str]:
        """Call the LLM classifier with a strict-JSON contract.

        Returns the chosen subskill name (or None) — never raises. Any
        network error, timeout, or malformed JSON results in ``None``.
        """
        if not self._classifier_prompt:
            return None
        if not candidates:
            return None

        threshold = float(self._config.get("confidence_threshold", 0.6))
        timeout_s = float(self._config.get("timeout_seconds", 1.5))
        model = (
            self._config.get("model")
            or os.getenv("SUMMARIZATION_MODEL", "gpt-5-mini")
        )
        max_catalog_chars = int(self._config.get("max_catalog_chars", 4000))

        # Build catalog text. Each entry: "- name — description"
        catalog_text = "\n".join(
            f"- {c['name']} — {c['description']}" for c in candidates
        )
        if len(catalog_text) > max_catalog_chars:
            catalog_text = catalog_text[:max_catalog_chars] + "\n- ... (catalog truncated)"

        prompt = (
            self._classifier_prompt
            .replace("{{CATALOG}}", catalog_text)
            .replace("{{THRESHOLD}}", f"{threshold:.2f}")
            .replace("{{USER_PROMPT}}", user_prompt.strip())
        )

        litellm_url, litellm_api_key = self._resolve_litellm(tenant_config)
        if not litellm_url:
            logger.info(
                "[subskill] no LiteLLM URL available (tenant_config missing) — skipping classifier"
            )
            return None

        headers = litellm_headers(
            api_key=litellm_api_key,
            feature="subskill_classify",
        )
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 120,
            "temperature": 0.0,
        }
        ensure_user(payload, fallback_user_id=user_id)
        url = f"{litellm_url.rstrip('/')}/chat/completions"

        try:
            loop = asyncio.get_event_loop()
            response = await asyncio.wait_for(
                loop.run_in_executor(
                    None,
                    lambda: requests.post(
                        url, json=payload, headers=headers, timeout=timeout_s
                    ),
                ),
                timeout=timeout_s + 0.5,
            )
        except asyncio.TimeoutError:
            logger.info(
                "[subskill] classifier timeout (%.2fs) — using base skill only",
                timeout_s,
            )
            return None
        except Exception as net_err:  # noqa: BLE001
            logger.info(
                "[subskill] classifier LLM call failed (%s) — using base skill only",
                net_err,
            )
            return None

        if response.status_code != 200:
            logger.info(
                "[subskill] classifier non-200 (%d) — using base skill only",
                response.status_code,
            )
            return None

        try:
            body = response.json()
            raw_text = (
                body.get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
                or ""
            )
        except (ValueError, KeyError, IndexError):
            logger.info("[subskill] could not parse LLM response — base skill only")
            return None

        parsed = _extract_json_object(raw_text)
        if not parsed:
            logger.info(
                "[subskill] classifier output was not valid JSON: %r — base skill only",
                raw_text[:120],
            )
            return None

        name = str(parsed.get("subskill", "")).strip()
        confidence_raw = parsed.get("confidence", 0.0)
        try:
            confidence = float(confidence_raw)
        except (TypeError, ValueError):
            confidence = 0.0
        reason = str(parsed.get("reason", "") or "").strip()

        if not name or name.lower() == "none":
            logger.info(
                "[subskill] classifier returned 'none' (conf=%.2f, reason=%r)",
                confidence,
                reason[:80],
            )
            return None
        if confidence < threshold:
            logger.info(
                "[subskill] classifier confidence %.2f below threshold %.2f — base skill only",
                confidence,
                threshold,
            )
            return None

        logger.info(
            "[subskill] classifier selected '%s' (conf=%.2f, reason=%r)",
            name,
            confidence,
            reason[:80],
        )
        return name

    @staticmethod
    def _resolve_litellm(tenant_config: Optional[Any]) -> tuple[str, str]:
        """Mirror the pattern used by DocumentRetrievalService — tenant
        config first, env fallback second.
        """
        if tenant_config is not None:
            url = getattr(tenant_config, "litellm_proxy_url", "") or ""
            key = getattr(tenant_config, "litellm_api_key", "") or ""
            if url:
                return url.rstrip("/"), key

        return (
            os.getenv("LITELLM_PROXY_URL", "").rstrip("/"),
            os.getenv("LITELLM_API_KEY", ""),
        )


# ---------------------------------------------------------------------------
# JSON extraction helper
# ---------------------------------------------------------------------------

_JSON_OBJECT_RE = re.compile(r"\{.*?\}", re.DOTALL)


def _extract_json_object(text: str) -> Optional[dict[str, Any]]:
    """Pull the first ``{...}`` object out of *text* and parse it.

    Tolerates leading/trailing prose, markdown fences, or other framing that
    chatty models occasionally emit despite a strict-JSON instruction.
    """
    if not text:
        return None
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        pass

    match = _JSON_OBJECT_RE.search(text)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None

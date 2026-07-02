"""
Evaluation Service

Runs two LLM-as-judge evaluations in the background after journey generation:
  1. Context Faithfulness — does the journey_builder.md system prompt help or impede
     the user's stated intent?
  2. Accuracy — are the generated steps technically correct?

Results are stored in an ephemeral in-memory dict keyed by chat_id and exposed via
GET /v1/evaluations/{chat_id}.
"""

import asyncio
import json
import logging
import os
import re
from datetime import UTC, datetime
from typing import TYPE_CHECKING

import requests
from core.mcp_connector import ensure_user, litellm_headers
from models.evaluation import (
    AccuracyResult,
    EvaluationPhase,
    EvaluationResult,
    EvaluationStatus,
    FaithfulnessResult,
)
from prompts.evaluation_prompts import ACCURACY_JUDGE_PROMPT, FAITHFULNESS_JUDGE_PROMPT

if TYPE_CHECKING:
    from models.tenant_config import TenantConfig

logger = logging.getLogger(__name__)

# Ephemeral store — keyed by chat_id, replaced on each new evaluation for the same chat.
_eval_store: dict[str, EvaluationResult] = {}


def get_evaluation_result(chat_id: str) -> EvaluationResult | None:
    return _eval_store.get(chat_id)


def clear_evaluation(chat_id: str) -> None:
    _eval_store.pop(chat_id, None)


class EvaluationService:
    """LLM-as-judge evaluation service for journey faithfulness and accuracy."""

    def _get_litellm_config(
        self, tenant_config: "TenantConfig | None" = None
    ) -> tuple[str, str]:
        if tenant_config:
            return (
                tenant_config.litellm_proxy_url.rstrip("/"),
                tenant_config.litellm_api_key or "",
            )
        return (
            os.getenv(
                "LITELLM_PROXY_URL",
                "http://litellm-alb-16342650.us-east-1.elb.amazonaws.com",
            ).rstrip("/"),
            os.getenv("LITELLM_API_KEY", ""),
        )

    def _call_llm_sync(
        self,
        messages: list[dict],
        model: str,
        litellm_url: str,
        litellm_api_key: str,
        max_tokens: int = 512,
        temperature: float = 0.0,
        user_id: str | None = None,
    ) -> str:
        """Synchronous LiteLLM call — run via run_in_executor for async compatibility."""
        url = f"{litellm_url}/chat/completions"

        headers = litellm_headers(
            api_key=litellm_api_key,
            feature="evaluation",
        )

        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        ensure_user(payload, fallback_user_id=user_id)

        resp = requests.post(url, json=payload, headers=headers, timeout=60)
        resp.raise_for_status()
        return (
            resp.json()
            .get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
        )

    async def _call_llm(
        self,
        messages: list[dict],
        model: str,
        litellm_url: str,
        litellm_api_key: str,
        max_tokens: int = 512,
        user_id: str | None = None,
    ) -> str:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self._call_llm_sync(
                messages, model, litellm_url, litellm_api_key, max_tokens, user_id=user_id
            ),
        )

    @staticmethod
    def _extract_json(raw: str) -> dict:
        """Three-layer JSON extractor: direct parse → fence-strip → object-hunt."""
        text = raw.strip()

        # Layer 1: direct parse
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # Layer 2: strip markdown code fences
        fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if fence_match:
            try:
                return json.loads(fence_match.group(1))
            except json.JSONDecodeError:
                pass

        # Layer 3: find first {...} object anywhere in the response
        obj_match = re.search(r"\{.*\}", text, re.DOTALL)
        if obj_match:
            try:
                return json.loads(obj_match.group(0))
            except json.JSONDecodeError:
                pass

        raise ValueError(
            f"Could not extract valid JSON from LLM response. "
            f"First 200 chars: {raw[:200]!r}"
        )

    @staticmethod
    def _safe_int_score(value: object) -> int:
        """Parse a score value defensively: handles int, float, or numeric string.
        Raises ValueError if the value cannot be converted to a valid 0-10 integer.
        """
        try:
            return max(0, min(10, int(float(str(value)))))
        except (ValueError, TypeError) as exc:
            raise ValueError(f"Judge returned unparseable score value: {value!r}") from exc

    async def _run_bare_journey(
        self,
        raw_user_messages: list[dict],
        model: str,
        litellm_url: str,
        litellm_api_key: str,
        user_id: str | None = None,
    ) -> str:
        """
        Call the model with ONLY the user messages and a minimal system prompt
        (no journey_builder.md) to get what the model would produce without context.
        """
        messages = [
            {
                "role": "system",
                "content": (
                    "You are a helpful assistant. "
                    "When the user describes a project or initiative, "
                    "outline a concise step-by-step plan to accomplish it."
                ),
            },
            *raw_user_messages,
        ]
        logger.info("[EVAL] Running bare journey call (no system prompt)")
        return await self._call_llm(
            messages, model, litellm_url, litellm_api_key, max_tokens=2048, user_id=user_id
        )

    async def _score_faithfulness(
        self,
        user_intent: str,
        with_context: str,
        without_context: str,
        model: str,
        litellm_url: str,
        litellm_api_key: str,
        user_id: str | None = None,
    ) -> FaithfulnessResult:
        prompt = FAITHFULNESS_JUDGE_PROMPT.format(
            user_intent=user_intent[:3000],
            with_context=with_context[:4000],
            without_context=without_context[:4000],
        )
        messages = [{"role": "user", "content": prompt}]
        raw = await self._call_llm(
            messages, model, litellm_url, litellm_api_key, max_tokens=768, user_id=user_id
        )

        try:
            parsed = self._extract_json(raw)
        except ValueError:
            logger.warning("[EVAL] Faithfulness JSON parse failed on first attempt, retrying...")
            messages.append({"role": "assistant", "content": raw})
            messages.append({
                "role": "user",
                "content": (
                    "Your response was not valid JSON. "
                    "Reply with only a raw JSON object matching the schema — "
                    "no markdown fences, no explanation outside the JSON."
                ),
            })
            raw = await self._call_llm(
                messages, model, litellm_url, litellm_api_key, max_tokens=768, user_id=user_id
            )
            parsed = self._extract_json(raw)  # raises if still broken

        if "score" not in parsed:
            raise ValueError(f"Judge response missing 'score' field. Keys present: {list(parsed.keys())}")
        raw_score = self._safe_int_score(parsed["score"])
        return FaithfulnessResult(
            score=round(max(0.0, min(1.0, raw_score / 10)), 2),
            reasoning=parsed.get("reasoning", ""),
            verdict=parsed.get("verdict", "neutral"),
        )

    async def _score_accuracy(
        self,
        user_intent: str,
        journey_output: str,
        model: str,
        litellm_url: str,
        litellm_api_key: str,
        user_id: str | None = None,
    ) -> AccuracyResult:
        prompt = ACCURACY_JUDGE_PROMPT.format(
            user_intent=user_intent[:3000],
            journey_output=journey_output[:4000],
        )
        messages = [{"role": "user", "content": prompt}]
        raw = await self._call_llm(
            messages, model, litellm_url, litellm_api_key, max_tokens=768, user_id=user_id
        )

        try:
            parsed = self._extract_json(raw)
        except ValueError:
            logger.warning("[EVAL] Accuracy JSON parse failed on first attempt, retrying...")
            messages.append({"role": "assistant", "content": raw})
            messages.append({
                "role": "user",
                "content": (
                    "Your response was not valid JSON. "
                    "Reply with only a raw JSON object matching the schema — "
                    "no markdown fences, no explanation outside the JSON."
                ),
            })
            raw = await self._call_llm(
                messages, model, litellm_url, litellm_api_key, max_tokens=768, user_id=user_id
            )
            parsed = self._extract_json(raw)  # raises if still broken

        if "score" not in parsed:
            raise ValueError(f"Judge response missing 'score' field. Keys present: {list(parsed.keys())}")
        raw_score = self._safe_int_score(parsed["score"])
        return AccuracyResult(
            score=round(max(0.0, min(1.0, raw_score / 10)), 2),
            reasoning=parsed.get("reasoning", ""),
            issues=parsed.get("issues", []),
        )

    async def run_evaluation(
        self,
        chat_id: str,
        phase: EvaluationPhase,
        raw_user_messages: list[dict],
        with_context_output: str,
        model: str,
        tenant_config: "TenantConfig | None" = None,
        user_id: str | None = None,
    ) -> None:
        """
        Run the full evaluation pipeline in the background.
        Stores the result (or partial failure) in _eval_store keyed by chat_id.

        This is designed to be fired via asyncio.create_task — it never raises.
        """
        result = EvaluationResult(chat_id=chat_id, phase=phase)
        _eval_store[chat_id] = result

        try:
            litellm_url, litellm_api_key = self._get_litellm_config(tenant_config)

            # Build the user intent string from raw messages
            user_intent = "\n".join(
                m.get("content", "") or ""
                for m in raw_user_messages
                if m.get("role") == "user"
            )[:5000]

            logger.info(
                "[EVAL] Starting %s evaluation for chat_id=%s model=%s",
                phase.value,
                chat_id,
                model,
            )

            # Step 1: bare run (needed for faithfulness comparison)
            bare_output = await self._run_bare_journey(
                raw_user_messages, model, litellm_url, litellm_api_key, user_id=user_id
            )
            logger.info("[EVAL] Bare run complete (%d chars)", len(bare_output))

            # Step 2: faithfulness + accuracy in parallel
            faithfulness_task = asyncio.create_task(
                self._score_faithfulness(
                    user_intent, with_context_output, bare_output, model, litellm_url, litellm_api_key, user_id=user_id
                )
            )
            accuracy_task = asyncio.create_task(
                self._score_accuracy(
                    user_intent, with_context_output, model, litellm_url, litellm_api_key, user_id=user_id
                )
            )
            gathered = await asyncio.gather(
                faithfulness_task, accuracy_task, return_exceptions=True
            )
            faithfulness_res = gathered[0]
            accuracy_res = gathered[1]

            if isinstance(faithfulness_res, BaseException):
                logger.warning("[EVAL] Faithfulness scoring failed: %s", faithfulness_res)
                faithfulness_res = None
            if isinstance(accuracy_res, BaseException):
                logger.warning("[EVAL] Accuracy scoring failed: %s", accuracy_res)
                accuracy_res = None

            result.faithfulness = faithfulness_res  # type: ignore[assignment]
            result.accuracy = accuracy_res  # type: ignore[assignment]
            result.status = EvaluationStatus.COMPLETE
            result.completed_at = datetime.now(tz=UTC)
            _eval_store[chat_id] = result

            logger.info(
                "[EVAL] Completed %s evaluation for chat_id=%s — faithfulness=%.2f accuracy=%.2f",
                phase.value,
                chat_id,
                result.faithfulness.score if result.faithfulness else -1,
                result.accuracy.score if result.accuracy else -1,
            )

        except Exception as exc:
            logger.error("[EVAL] Evaluation failed for chat_id=%s: %s", chat_id, exc, exc_info=True)
            result.status = EvaluationStatus.FAILED
            result.error = str(exc)
            result.completed_at = datetime.now(tz=UTC)
            _eval_store[chat_id] = result


# Module-level singleton
_evaluation_service = EvaluationService()


def get_evaluation_service() -> EvaluationService:
    return _evaluation_service

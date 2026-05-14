"""
Intent Classifier — single LLM call that returns a structured IntentSchema.

Replaces the two-step flow:
  1. scope_router  → S2 or S3  (Nitin — unchanged)
  2. detect_gwp_task_type() → one word  (replaced by this service)

This service is called from GWPJourneyHandler.classify() once scope is locked
to S3. It extracts the full GWPSchema (task_type + detail fields) in one call
instead of just a task_type string.

For S2 (M1), M1Schema is available but not yet wired — M1 path does not need
structured parameter extraction right now (planner works from raw messages).
"""

from __future__ import annotations

import json
import logging
import os
import re

from models.chat_completion import ChatCompletionRequest, ChatMessage
from models.intent_schema import (
    EnhancementDetail,
    GreenFieldDetail,
    GWPSchema,
    MigrationDetail,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# System prompt — instructs the LLM to output structured JSON matching GWPSchema
# ---------------------------------------------------------------------------

_GWP_CLASSIFY_SYSTEM = """\
You are a code-task classifier. The user has already been confirmed as wanting \
a software engineering task (greenfield, enhancement, or migration).

Your job: read the user's message and return a JSON object that fills the fields \
you can extract. Leave fields as null if not mentioned.

TASK TYPES:
  greenfield  — building a brand-new application from scratch (no existing codebase)
  enhancement — adding features, fixing bugs, refactoring, or improving an existing codebase
  migration   — porting/rewriting an existing codebase to a new language or framework

OUTPUT FORMAT — return ONLY this JSON, nothing else:

For greenfield:
{
  "task_type": "greenfield",
  "what_to_build": "<description or null>",
  "target_language": "<language or null>",
  "target_framework": "<framework or null>",
  "project_name": "<name or null>",
  "deployment_target": "<target or null>",
  "additional_requirements": "<extra notes or null>"
}

For enhancement:
{
  "task_type": "enhancement",
  "feature_description": "<full description of change or null>",
  "codebase_location": "<GitHub URL or 'file_upload' or 'local' or null>",
  "existing_language": "<language or null>",
  "existing_framework": "<framework or null>",
  "what_to_change": "<short label or null>",
  "change_type": "<feature|bug_fix|refactor|optimise|containerise|integrate or null>",
  "project_name": "<name or null>",
  "deployment_target": "<target or null>",
  "additional_requirements": "<extra notes or null>"
}

For migration:
{
  "task_type": "migration",
  "target_language": "<language or null>",
  "codebase_location": "<GitHub URL or 'file_upload' or 'local' or null>",
  "source_language": "<language or null>",
  "source_framework": "<framework or null>",
  "target_framework": "<framework or null>",
  "migration_scope": "<scope or null>",
  "project_name": "<name or null>",
  "deployment_target": "<target or null>",
  "additional_requirements": "<extra notes or null>"
}

RULES:
- codebase_location: if a GitHub URL is present in the message, use it verbatim.
  If the user says "local" or "my machine" set "local". If files are attached set "file_upload".
  Otherwise null.
- Return ONLY the JSON object. No explanation, no markdown fences.
"""

_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*([\s\S]*?)```", re.IGNORECASE)


def _parse_gwp_schema(raw: str) -> GWPSchema | None:
    """Parse LLM raw text into a GWPSchema. Returns None on failure."""
    # Strip markdown fences if present
    fence_match = _JSON_FENCE_RE.search(raw)
    json_str = fence_match.group(1).strip() if fence_match else raw.strip()

    try:
        data = json.loads(json_str)
    except json.JSONDecodeError:
        logger.warning("[INTENT_CLASSIFIER] JSON parse failed: %r", json_str[:200])
        return None

    task_type = data.get("task_type", "").lower()

    try:
        if task_type == "greenfield":
            detail = GreenFieldDetail(**{k: v for k, v in data.items() if k != "task_type"}, task_type="greenfield")
        elif task_type == "enhancement":
            detail = EnhancementDetail(**{k: v for k, v in data.items() if k != "task_type"}, task_type="enhancement")
        elif task_type == "migration":
            detail = MigrationDetail(**{k: v for k, v in data.items() if k != "task_type"}, task_type="migration")
        else:
            logger.warning("[INTENT_CLASSIFIER] Unknown task_type: %r", task_type)
            return GWPSchema(intent="GWP", task_type=None, detail=None)

        return GWPSchema(intent="GWP", task_type=task_type, detail=detail)

    except Exception as exc:
        logger.warning("[INTENT_CLASSIFIER] Schema construction failed: %s", exc)
        return GWPSchema(intent="GWP", task_type=None, detail=None)


class IntentClassifier:
    """Single-call LLM classifier that returns a structured GWPSchema.

    Instantiate once and call classify_gwp() per S3-locked turn.
    Falls back to a bare GWPSchema(task_type=None) on any error so the
    blocking-field loop will ask the user clarifying questions rather than crash.
    """

    async def classify_gwp(
        self,
        user_message: str,
        tenant_config,
        context_messages: list | None = None,
    ) -> GWPSchema:
        """Classify a confirmed S3 message into a full GWPSchema.

        context_messages: recent conversation messages (role/content dicts or
        ChatMessage objects) provided on follow-up turns so the LLM understands
        short answers like "GitHub" or "local" in context.

        Returns a GWPSchema. task_type and detail may be None if extraction
        failed — the caller's blocking-field check will handle follow-up questions.
        """
        if not user_message or not user_message.strip():
            logger.warning("[INTENT_CLASSIFIER] Empty message — returning bare GWPSchema")
            return GWPSchema(intent="GWP", task_type=None, detail=None)

        # Build the user content for the classifier.
        # On follow-up turns (context_messages provided), prepend the last 3
        # conversation turns so the LLM understands short answers in context.
        if context_messages:
            # Only include user/assistant turns — never system messages.
            # The system message is the full planning prompt (~18k tokens) and
            # would cause the LLM to generate a plan instead of classifier JSON.
            _recent = [
                _m for _m in context_messages
                if (getattr(_m, "role", None) or (_m.get("role") if isinstance(_m, dict) else "")) in ("user", "assistant")
            ][-6:]  # at most last 3 exchanges (6 messages)
            _ctx_lines = []
            for _m in _recent:
                _role = getattr(_m, "role", None) or (_m.get("role") if isinstance(_m, dict) else "user")
                _content = getattr(_m, "content", None) or (_m.get("content") if isinstance(_m, dict) else "")
                if _role and _content:
                    _ctx_lines.append(f"{_role.upper()}: {_content}")
            _classifier_input = "\n".join(_ctx_lines) if _ctx_lines else user_message
        else:
            _classifier_input = user_message

        try:
            # Import here to avoid circular imports at module load time
            from core.mcp_connector import MCPConnector

            _req = ChatCompletionRequest(
                model=os.getenv("CHAT_MODEL", "bedrock-claude-3-5-sonnet"),
                messages=[
                    ChatMessage(role="system", content=_GWP_CLASSIFY_SYSTEM),
                    ChatMessage(role="user", content=_classifier_input),
                ],
                temperature=0.0,
                max_tokens=300,
                stream=False,
            )
            _connector = MCPConnector(
                tenant_config=tenant_config,
                include_mcp_tools=False,
            )
            _resp = await _connector.chat_completion(_req)

            if _resp and _resp.choices:
                raw = (_resp.choices[0].message.content or "").strip()
                logger.info("[INTENT_CLASSIFIER] Raw LLM output: %r", raw[:300])
                schema = _parse_gwp_schema(raw)
                if schema:
                    logger.info(
                        "[INTENT_CLASSIFIER] Classified as task_type=%s",
                        schema.task_type,
                    )
                    return schema

        except Exception as exc:
            logger.warning(
                "[INTENT_CLASSIFIER] LLM call failed — returning bare GWPSchema: %s", exc
            )

        return GWPSchema(intent="GWP", task_type=None, detail=None)

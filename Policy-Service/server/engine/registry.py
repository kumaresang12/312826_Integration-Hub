"""Rule type registry for policy execution."""
from __future__ import annotations

from typing import Any, Callable

from ..models import EvaluateInput
from . import rules

Evaluator = Callable[..., list[rules.RuleViolation]]


def eval_restricted_document(
    inputs: list[EvaluateInput],
    parameters: dict[str, Any],
    *,
    severity_default: str,
    context: dict[str, Any] | None = None,
) -> list[rules.RuleViolation]:
    return rules.eval_restricted_document(inputs, parameters, severity_default=severity_default)


def eval_banned_filetype(
    inputs: list[EvaluateInput],
    parameters: dict[str, Any],
    *,
    severity_default: str,
    context: dict[str, Any] | None = None,
) -> list[rules.RuleViolation]:
    return rules.eval_banned_filetype(inputs, parameters, severity_default=severity_default)


def eval_low_trust(
    inputs: list[EvaluateInput],
    parameters: dict[str, Any],
    *,
    severity_default: str,
    context: dict[str, Any] | None = None,
) -> list[rules.RuleViolation]:
    return rules.eval_low_trust(
        inputs, parameters, context=context or {}, severity_default=severity_default
    )


def eval_allowed_filetypes(
    inputs: list[EvaluateInput],
    parameters: dict[str, Any],
    *,
    severity_default: str,
    context: dict[str, Any] | None = None,
) -> list[rules.RuleViolation]:
    return rules.eval_allowed_filetypes(
        inputs, parameters, severity_default=severity_default, context=context
    )


def eval_pii_scan(
    inputs: list[EvaluateInput],
    parameters: dict[str, Any],
    *,
    severity_default: str,
    context: dict[str, Any] | None = None,
) -> list[rules.RuleViolation]:
    return rules.eval_pii_scan(
        inputs, parameters, severity_default=severity_default, context=context
    )


def eval_duplicate_content(
    inputs: list[EvaluateInput],
    parameters: dict[str, Any],
    *,
    severity_default: str,
    context: dict[str, Any] | None = None,
) -> list[rules.RuleViolation]:
    return rules.eval_duplicate_content(
        inputs, parameters, context=context or {}, severity_default=severity_default
    )


def eval_stale_content(
    inputs: list[EvaluateInput],
    parameters: dict[str, Any],
    *,
    severity_default: str,
    context: dict[str, Any] | None = None,
) -> list[rules.RuleViolation]:
    return rules.eval_stale_content(
        inputs, parameters, context=context or {}, severity_default=severity_default
    )


def eval_relevance_threshold(
    inputs: list[EvaluateInput],
    parameters: dict[str, Any],
    *,
    severity_default: str,
    context: dict[str, Any] | None = None,
) -> list[rules.RuleViolation]:
    return rules.eval_relevance_threshold(
        inputs, parameters, context=context, severity_default=severity_default
    )


_REGISTRY: dict[str, Evaluator] = {
    "restricted_document": eval_restricted_document,
    "banned_filetype": eval_banned_filetype,
    "low_trust": eval_low_trust,
    "allowed_filetypes": eval_allowed_filetypes,
    "pii_scan": eval_pii_scan,
    "duplicate_content": eval_duplicate_content,
    "stale_content": eval_stale_content,
    "relevance_threshold": eval_relevance_threshold,
}


def get_evaluator(rule_type: str) -> Evaluator | None:
    return _REGISTRY.get(rule_type)


def known_rule_types() -> list[str]:
    return sorted(_REGISTRY.keys())

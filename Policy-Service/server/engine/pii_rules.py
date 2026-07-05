"""Regex PII recognizers (mirrors EM alerts/pii.py — dependency-free)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Optional


@dataclass(frozen=True)
class PiiMatch:
    entity: str
    label: str
    severity: str
    value: str


@dataclass(frozen=True)
class Recognizer:
    name: str
    label: str
    severity: str
    pattern: re.Pattern
    validator: Optional[Callable[[str], bool]] = None


def _luhn_ok(value: str) -> bool:
    digits = [int(c) for c in re.sub(r"\D", "", value)]
    if not 13 <= len(digits) <= 19:
        return False
    checksum, parity = 0, len(digits) % 2
    for i, d in enumerate(digits):
        if i % 2 == parity:
            d *= 2
            if d > 9:
                d -= 9
        checksum += d
    return checksum % 10 == 0


def _ipv4_ok(value: str) -> bool:
    parts = value.split(".")
    return len(parts) == 4 and all(p.isdigit() and 0 <= int(p) <= 255 for p in parts)


_BUILTIN: tuple[Recognizer, ...] = (
    Recognizer("email", "Email address", "high",
               re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    Recognizer("us_ssn", "US SSN", "critical",
               re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    Recognizer("credit_card", "Credit card", "critical",
               re.compile(r"\b(?:\d[ -]?){13,19}\b"), validator=_luhn_ok),
    Recognizer("phone", "Phone number", "medium",
               re.compile(r"\b(?:\+?\d{1,3}[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}\b")),
    Recognizer("ip_address", "IP address", "low",
               re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), validator=_ipv4_ok),
    Recognizer("aws_access_key", "AWS access key", "critical",
               re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
)


def scan_text(text: str, entities: tuple[str, ...] = ()) -> list[PiiMatch]:
    if not text:
        return []
    wanted = set(entities) if entities else {r.name for r in _BUILTIN}
    out: list[PiiMatch] = []
    for rec in _BUILTIN:
        if rec.name not in wanted:
            continue
        for m in rec.pattern.finditer(text):
            value = m.group(0)
            if rec.validator and not rec.validator(value):
                continue
            out.append(PiiMatch(rec.name, rec.label, rec.severity, value))
    return out

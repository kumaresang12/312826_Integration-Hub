"""Pure path resolution and value transforms for the declarative connector.

No ``eval``/``exec`` is used anywhere here — everything is explicit string,
dict, and list traversal so arbitrary (untrusted) config cannot execute code.

Path syntax (lightweight, dependency-free):
  - ``"$"``            → the root object itself.
  - ``"a.b.c"``        → nested dict access.
  - ``"a[].b"``        → for each item of list ``a``, resolve ``b``; returns a
                          flattened list. Only one ``[]`` segment is supported
                          per expression (sufficient for the known API shapes).
  - A trailing ``"a"`` where ``a`` is a list returns the list as-is.

Empty means ``None``, ``""``, ``[]`` or ``{}`` — used by :func:`pick` to skip
to the next candidate path.
"""

from __future__ import annotations

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# Runtime credential marker: ${env:VAR_NAME}. Distinct from the config-load
# ${VAR} interpolation so secrets are resolved at request time and never stored
# in the assembled config / DB.
_ENV_MARKER = re.compile(r"\$\{env:(\w+)\}")


def is_empty(value: Any) -> bool:
    """Return True for values treated as "no result" by :func:`pick`."""
    if value is None:
        return True
    if isinstance(value, (str, list, dict, tuple)) and len(value) == 0:
        return True
    return False


def resolve_env_markers(value: Any, getenv) -> Any:
    """Resolve ``${env:VAR}`` markers inside a string using *getenv*.

    Non-string values pass through unchanged. Missing variables resolve to an
    empty string (and log a warning) so a misconfigured credential fails the
    downstream auth call rather than leaking the literal marker.
    """
    if not isinstance(value, str):
        return value

    missing: list[str] = []

    def _repl(match: re.Match) -> str:
        var = match.group(1)
        resolved = getenv(var)
        if resolved is None:
            missing.append(var)
            return ""
        return resolved

    out = _ENV_MARKER.sub(_repl, value)
    if missing:
        logger.warning(
            "[CONNECTOR] Unresolved credential env var(s): %s", sorted(set(missing))
        )
    return out


def resolve_path(obj: Any, path: str) -> Any:
    """Resolve a dotted path in *obj*.

    Supported segment forms (dependency-free, no ``eval``):
      - ``a.b.c``     → nested dict access.
      - ``a[]``       → wildcard over a list → flattened list of the remainder.
      - ``a[0]``      → index into a list (negative indices allowed).
      - ``0`` / ``[0]`` → index the current object when it is a list.
      - ``$`` / ``""``  → the object itself.
    """
    if path is None:
        return None
    path = path.strip()
    if path == "" or path == "$":
        return obj
    return _resolve_tokens(obj, _tokenize(path))


_SEG_BRACKET = re.compile(r"\[\]|\[-?\d+\]")
_SEG_BASE = re.compile(r"^(\w*)")


def _tokenize(path: str) -> list[tuple]:
    tokens: list[tuple] = []
    for seg in path.split("."):
        if seg == "$" or seg == "":
            continue
        base = _SEG_BASE.match(seg).group(1)
        if base != "":
            if base.lstrip("-").isdigit():
                tokens.append(("index", int(base)))
            else:
                tokens.append(("key", base))
        for br in _SEG_BRACKET.findall(seg):
            if br == "[]":
                tokens.append(("wild",))
            else:
                tokens.append(("index", int(br[1:-1])))
    return tokens


def _resolve_tokens(obj: Any, tokens: list[tuple]) -> Any:
    if obj is None:
        return None
    if not tokens:
        return obj
    tok = tokens[0]
    rest = tokens[1:]

    if tok[0] == "key":
        if not isinstance(obj, dict):
            return None
        return _resolve_tokens(obj.get(tok[1]), rest)

    if tok[0] == "index":
        if not isinstance(obj, (list, tuple)):
            return None
        idx = tok[1]
        if idx >= len(obj) or idx < -len(obj):
            return None
        return _resolve_tokens(obj[idx], rest)

    # wildcard
    if not isinstance(obj, list):
        obj = [] if obj is None else [obj]
    if not rest:
        return list(obj)
    collected: list[Any] = []
    for item in obj:
        resolved = _resolve_tokens(item, rest)
        if resolved is None:
            continue
        if isinstance(resolved, list):
            collected.extend(resolved)
        else:
            collected.append(resolved)
    return collected


def pick(obj: Any, paths: list[str], default: Any = None) -> Any:
    """Return the first non-empty value among *paths* resolved against *obj*."""
    for path in paths or []:
        value = resolve_path(obj, path)
        if not is_empty(value):
            return value
    return default


def apply_transforms(value: Any, transforms: list[Any]) -> Any:
    """Apply an ordered list of ``TransformSpec`` (or dicts) to *value*."""
    for spec in transforms or []:
        op = _attr(spec, "op")
        value = _apply_one(value, op, spec)
    return value


def _apply_one(value: Any, op: str, spec: Any) -> Any:
    default = _attr(spec, "default")
    try:
        if op == "regex_extract":
            pattern = _attr(spec, "pattern") or ""
            group = _attr(spec, "group") or 1
            match = re.search(pattern, str(value)) if value is not None else None
            return match.group(group) if match else default
        if op == "regex_strip":
            pattern = _attr(spec, "pattern") or ""
            replacement = _attr(spec, "replacement") or ""
            if value is None:
                return default
            stripped = re.sub(pattern, replacement, str(value)).strip()
            return stripped if stripped else default
        if op == "split":
            delimiter = _attr(spec, "delimiter") or ","
            if not isinstance(value, str):
                return value
            return [p.strip() for p in value.split(delimiter) if p.strip()]
        if op == "to_int":
            try:
                return int(float(value))
            except (TypeError, ValueError):
                return default
        if op == "to_float":
            try:
                return float(value)
            except (TypeError, ValueError):
                return default
        if op == "multiply":
            factor = _attr(spec, "factor")
            try:
                return float(value) * float(factor)
            except (TypeError, ValueError):
                return default
        if op == "strip":
            return str(value).strip() if value is not None else default
        if op == "lower":
            return str(value).lower() if value is not None else default
        if op == "upper":
            return str(value).upper() if value is not None else default
    except Exception as exc:  # noqa: BLE001 — never let a transform crash retrieval
        logger.warning("[CONNECTOR] transform '%s' failed: %s", op, exc)
        return default
    logger.warning("[CONNECTOR] unknown transform op '%s' — ignored", op)
    return value


def resolve_field(obj: Any, field_map: Any) -> Any:
    """Resolve a ``FieldMap`` (or dict) against *obj* → a single value.

    Order: candidate ``paths`` (first non-empty) → ``const`` → then transforms →
    then ``default`` when the result is still empty.
    """
    if field_map is None:
        return None
    paths = _attr(field_map, "paths") or []
    const = _attr(field_map, "const")
    default = _attr(field_map, "default")
    transforms = _attr(field_map, "transforms") or []

    value = pick(obj, paths) if paths else None
    if is_empty(value):
        value = const

    value = apply_transforms(value, transforms)

    if is_empty(value):
        return default
    return value


def humanize_key(key: str) -> str:
    """``direct_links`` → ``Direct Links``."""
    return str(key).replace("_", " ").title()


def _attr(obj: Any, name: str, default: Any = None) -> Any:
    """Read *name* from a pydantic model or a plain dict."""
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)

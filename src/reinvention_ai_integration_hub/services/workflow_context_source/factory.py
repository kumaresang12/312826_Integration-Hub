"""
Factory for WorkflowContextSource implementations.

Resolves a source_type string from the tenant's workflow_ask_mode_config
to the correct WorkflowContextSource subclass.

To register a new source type:
  1. Create a new module in this package (e.g. s3_source.py).
  2. Subclass WorkflowContextSource.
  3. Add an entry to _SOURCE_REGISTRY below.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from .base import WorkflowContextSource

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)

# Registry: source_type → lazy import callable
# Using lambdas for lazy loading so unused dependencies are never imported.
_SOURCE_REGISTRY: dict[str, type[WorkflowContextSource]] = {}


def _get_temporal_source() -> type[WorkflowContextSource]:
    from .temporal_source import TemporalWorkflowContextSource
    return TemporalWorkflowContextSource


_SOURCE_FACTORY: dict[str, callable] = {
    "temporal": _get_temporal_source,
    # Future sources — add entries here, e.g.:
    # "postgresql": _get_postgresql_source,
    # "s3":         _get_s3_source,
    # "elasticsearch": _get_elasticsearch_source,
}


def get_workflow_context_source(source_type: str = "temporal") -> WorkflowContextSource:
    """
    Return an instantiated WorkflowContextSource for the given source_type.

    Args:
        source_type: One of the registered source types (default: "temporal").

    Raises:
        ValueError: If source_type is not registered.
    """
    factory_fn = _SOURCE_FACTORY.get(source_type)
    if factory_fn is None:
        available = ", ".join(_SOURCE_FACTORY.keys())
        raise ValueError(
            f"Unknown workflow context source_type='{source_type}'. "
            f"Available: {available}"
        )
    source_class = factory_fn()
    logger.debug("[WORKFLOW_CTX] Resolved source_type=%s → %s", source_type, source_class.__name__)
    return source_class()

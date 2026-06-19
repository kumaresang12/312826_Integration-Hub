"""
Backward-compatibility shim
============================

The implementation has moved to ``ams/template_service.py``.
This module re-exports ``MethodOneTemplateService`` so any existing import
paths continue to work without change.
"""

from ams.template_service import MethodOneTemplateService  # noqa: F401

__all__ = ["MethodOneTemplateService"]

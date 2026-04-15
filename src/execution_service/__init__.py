"""
Execution Service
=================

Standalone execution service for journey workflows.
Manages journey lifecycle (create, update, execute, stream, cancel) with
Temporal as the sole persistence and orchestration backend.

This package is deployed alongside the Journey Builder service in the same
container but is designed for independent deployment when needed.
"""

__version__ = "1.0.0"

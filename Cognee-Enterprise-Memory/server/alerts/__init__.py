"""Alerts module — a separate plane on top of Cognee EM.

Provides:
* persistence (``store``)         — em_alerts + em_alert_events (em schema)
* detectors (``detectors``)       — ingestion/scheduled detection framework
* lifecycle + SLA (``service``)   — Open → Acknowledged → Resolved/Dismissed
* HTTP API (``router``)           — /api/v1/alerts/*
* demo seed (``seed``)            — Figma-matching sample data

Wiring (in server/main.py): call ``store.init_alerts_store()`` at startup
(after the base store) and include ``router.router``.
"""
from __future__ import annotations

from . import detectors, ingest_guard, models, router, seed, service, store

__all__ = ["detectors", "ingest_guard", "models", "router", "seed", "service", "store"]

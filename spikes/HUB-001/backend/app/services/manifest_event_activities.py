"""
Activity for emitting manifest events to Kafka.
Signature is stable: (correlation_ids, event_type, journey_type, payload).
The emitter adapts to Avro; we never change this for schema evolution.
"""
from typing import Dict, Any, Optional
from temporalio import activity

from app.services.manifest_event_emitter import emit as _emit


@activity.defn(name="emit_manifest_event")
async def emit_manifest_event(
    correlation_ids: Dict[str, str],
    event_type: str,
    journey_type: Optional[str],
    payload: Dict[str, Any],
) -> None:
    """Emit a manifest event. Emitter catches and logs on Kafka failure; does not raise."""
    _emit(
        correlation_ids=correlation_ids,
        event_type=event_type,
        journey_type=journey_type,
        payload=payload,
    )

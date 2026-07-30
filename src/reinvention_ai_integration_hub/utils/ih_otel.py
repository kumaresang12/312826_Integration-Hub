"""OTel span helpers for IH journey and stream observability.

These functions emit instant child spans into the active trace so that
HyperDX can surface journey / stream outcome KPIs without depending on
the Kafka control-team event pipeline.
"""

from opentelemetry import trace
from opentelemetry.trace import StatusCode

tracer = trace.get_tracer("integration-hub")


def record_stream_completed(
    *,
    latency_ms: int | None = None,
    total_chunks: int | None = None,
    total_characters: int | None = None,
    task_name: str | None = None,
    model: str | None = None,
) -> None:
    """Emit a hub.stream.completed span. Call immediately after the stream closes."""
    with tracer.start_as_current_span("hub.stream.completed") as span:
        if latency_ms is not None:
            span.set_attribute("stream.latency_ms", int(latency_ms))
        if total_chunks is not None:
            span.set_attribute("stream.total_chunks", int(total_chunks))
        if total_characters is not None:
            span.set_attribute("stream.total_characters", int(total_characters))
        if task_name:
            span.set_attribute("stream.task_name", task_name)
        if model:
            span.set_attribute("stream.model", model)


def record_journey_execution_completed(
    *,
    steps_completed: int | None = None,
    steps_failed: int | None = None,
    steps_skipped: int | None = None,
    total_steps: int | None = None,
    latency_ms: int | None = None,
) -> None:
    """Emit a hub.journey.execution.completed span when all steps succeed."""
    with tracer.start_as_current_span("hub.journey.execution.completed") as span:
        span.set_attribute("journey.status", "success")
        if steps_completed is not None:
            span.set_attribute("journey.steps_completed", int(steps_completed))
        if steps_failed is not None:
            span.set_attribute("journey.steps_failed", int(steps_failed))
        if steps_skipped is not None:
            span.set_attribute("journey.steps_skipped", int(steps_skipped))
        if total_steps is not None:
            span.set_attribute("journey.total_steps", int(total_steps))
        if latency_ms is not None:
            span.set_attribute("journey.latency_ms", int(latency_ms))


def record_journey_execution_failed(
    *,
    steps_completed: int | None = None,
    steps_failed: int | None = None,
    steps_skipped: int | None = None,
    total_steps: int | None = None,
    latency_ms: int | None = None,
) -> None:
    """Emit a hub.journey.execution.failed span when execution ends with failures."""
    with tracer.start_as_current_span("hub.journey.execution.failed") as span:
        span.set_status(StatusCode.ERROR)
        span.set_attribute("journey.status", "failed")
        if steps_completed is not None:
            span.set_attribute("journey.steps_completed", int(steps_completed))
        if steps_failed is not None:
            span.set_attribute("journey.steps_failed", int(steps_failed))
        if steps_skipped is not None:
            span.set_attribute("journey.steps_skipped", int(steps_skipped))
        if total_steps is not None:
            span.set_attribute("journey.total_steps", int(total_steps))
        if latency_ms is not None:
            span.set_attribute("journey.latency_ms", int(latency_ms))


def record_token_usage(
    *,
    purpose: str,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    total_tokens: int,
    cost_usd: float | str,
    latency_ms: int,
    tenant_id: str = "",
    user_id: str = "",
) -> None:
    """Emit a llm.token_usage span for one LLM call.

    purpose values: answer_generation, chunk_reranking, ingestion_embedding,
      arc_query_optimization, arc_entity_selection, method_one_sa_selection,
      step_execution, planning, ask_mode (IH-specific purposes)
    """
    with tracer.start_as_current_span("llm.token_usage") as span:
        span.set_attribute("token.purpose", str(purpose))
        span.set_attribute("token.model", str(model))
        span.set_attribute("token.prompt_tokens", int(prompt_tokens))
        span.set_attribute("token.completion_tokens", int(completion_tokens))
        span.set_attribute("token.total_tokens", int(total_tokens))
        span.set_attribute("token.cost_usd", float(cost_usd) if cost_usd else 0.0)
        span.set_attribute("token.latency_ms", int(latency_ms))
        span.set_attribute("token.tenant_id", str(tenant_id))
        span.set_attribute("token.user_id", str(user_id))

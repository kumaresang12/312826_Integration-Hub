"""
Journey Executor Module
Sequential execution engine for agent-matched plans
"""

__all__ = [
    "NormalizedStep",
    "NormalizedPlan",
    "ResolvedAgent",
    "StepResult",
    "StepEvent",
    "ExecutionResult",
    "ExecutionStatus",
    "StepEventType",
    "HITLToolResponse",
    "PlanNormalizer",
    "Activity",
    "ExecuteStepActivity",
    "StepExecutor",
    "ExecutionOrchestrator",
    "HITLDetector",
    "HITLScenario",
]


def __getattr__(name: str):
    """Lazy exports to keep Temporal workflow imports sandbox-safe."""
    if name in {
        "NormalizedStep",
        "NormalizedPlan",
        "ResolvedAgent",
        "StepResult",
        "StepEvent",
        "ExecutionResult",
        "ExecutionStatus",
        "StepEventType",
        "HITLToolResponse",
    }:
        from .models import (
            NormalizedStep,
            NormalizedPlan,
            ResolvedAgent,
            StepResult,
            StepEvent,
            ExecutionResult,
            ExecutionStatus,
            StepEventType,
            HITLToolResponse,
        )

        return {
            "NormalizedStep": NormalizedStep,
            "NormalizedPlan": NormalizedPlan,
            "ResolvedAgent": ResolvedAgent,
            "StepResult": StepResult,
            "StepEvent": StepEvent,
            "ExecutionResult": ExecutionResult,
            "ExecutionStatus": ExecutionStatus,
            "StepEventType": StepEventType,
            "HITLToolResponse": HITLToolResponse,
        }[name]

    if name == "PlanNormalizer":
        from .normalizer import PlanNormalizer

        return PlanNormalizer

    if name in {"Activity", "ExecuteStepActivity"}:
        from .activity import Activity, ExecuteStepActivity

        return {"Activity": Activity, "ExecuteStepActivity": ExecuteStepActivity}[name]

    if name == "StepExecutor":
        from .step_executor import StepExecutor

        return StepExecutor

    if name == "ExecutionOrchestrator":
        from .execution_orchestrator import ExecutionOrchestrator

        return ExecutionOrchestrator

    if name in {"HITLDetector", "HITLScenario"}:
        from .hitl_detector import HITLDetector, HITLScenario

        return {"HITLDetector": HITLDetector, "HITLScenario": HITLScenario}[name]

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

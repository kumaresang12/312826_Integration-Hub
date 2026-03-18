"""
Temporal Workflow Implementation
Plan-based dynamic workflow execution (no Kafka; manifest events use JourneyWorkflow + skyhigh.manifest.events.v1)
"""
import uuid
from datetime import timedelta, datetime
from typing import Dict, Any, Optional
from temporalio import workflow
from temporalio.common import RetryPolicy

from app.services.temporal_activities import StepExecutionActivity
from app.schemas.events import CorrelationIds


@workflow.defn
class PlanExecutionWorkflow:
    """
    Dynamic plan execution workflow.
    Executes steps from a plan schema sequentially with event emission.
    """
    
    @workflow.run
    async def run(
        self,
        plan: Dict[str, Any],
        session_id: str,
        tenant_id: str,
        journey_id: Optional[str] = None,
        trace_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Execute plan with dynamic step execution.
        
        Args:
            plan: Plan schema dictionary with name, description, steps, metadata
            session_id: Session identifier
            tenant_id: Tenant identifier for isolation
            journey_id: Journey identifier (auto-generated if not provided)
            trace_id: Trace identifier (auto-generated if not provided)
        
        Returns:
            Complete execution result with all step results
        """
        workflow_start_time = workflow.now()
        
        # Generate correlation IDs
        if journey_id is None:
            journey_id = plan.get("journey_id") or f"journey-{uuid.uuid4().hex[:8]}"
        
        if trace_id is None:
            trace_id = f"trace-{uuid.uuid4().hex[:8]}"
        
        workflow_info = workflow.info()
        workflow_run_id = f"{workflow_info.workflow_id}-{workflow_info.run_id}"
        
        correlation_ids = CorrelationIds(
            tenant_id=tenant_id,
            journey_id=journey_id,
            workflow_run_id=workflow_run_id,
            trace_id=trace_id
        )
        
        plan_name = plan.get("name", "Unknown Plan")
        plan_description = plan.get("description", "")
        steps = plan.get("steps", [])
        
        workflow.logger.info(
            f"Starting plan execution: {plan_name} "
            f"(tenant={tenant_id}, journey={journey_id}, steps={len(steps)})"
        )
        
        # Execute steps sequentially
        step_results = {}
        previous_results = {}
        failed_step_id = None
        error_message = None
        
        try:
            for step_index, step in enumerate(steps):
                step_id = step.get("id", f"step{step_index}")
                
                workflow.logger.info(
                    f"Executing step {step_index + 1}/{len(steps)}: {step_id}"
                )
                
                # Execute step with retry policy
                step_result = await workflow.execute_activity(
                    StepExecutionActivity.execute_step,
                    args=[
                        step,
                        step_index,
                        previous_results,
                        correlation_ids.model_dump()
                    ],
                    start_to_close_timeout=timedelta(minutes=5),
                    retry_policy=RetryPolicy(
                        initial_interval=timedelta(seconds=1),
                        backoff_coefficient=2.0,
                        maximum_interval=timedelta(seconds=30),
                        maximum_attempts=3,
                    ),
                )
                
                # Store result
                step_results[step_id] = step_result
                previous_results[step_id] = step_result
                
                workflow.logger.info(
                    f"Step {step_id} completed: {step_result.get('status', 'unknown')}"
                )
            
            # Calculate total duration
            workflow_end_time = workflow.now()
            total_duration_ms = (workflow_end_time - workflow_start_time).total_seconds() * 1000
            
            workflow.logger.info(
                f"Plan execution completed: {plan_name} "
                f"(duration={total_duration_ms:.2f}ms, steps={len(steps)})"
            )
            
            return {
                "session_id": session_id,
                "tenant_id": tenant_id,
                "journey_id": journey_id,
                "workflow_run_id": workflow_run_id,
                "trace_id": trace_id,
                "plan_name": plan_name,
                "status": "completed",
                "total_duration_ms": total_duration_ms,
                "steps_completed": len(steps),
                "step_results": step_results,
                "correlation_ids": correlation_ids.model_dump()
            }
            
        except Exception as e:
            # Journey failed
            error_message = str(e)
            workflow_end_time = workflow.now()
            total_duration_ms = (workflow_end_time - workflow_start_time).total_seconds() * 1000
            
            workflow.logger.error(
                f"Plan execution failed: {plan_name} - {error_message}"
            )
            
            raise

"""
JourneyWorkflow: executes compiled manifests (DAG). Emits to Kafka via emit_manifest_event.
Input: compiled_journey, tenant_id?, trace_id?. Emitter adapts to Avro; activity signature is stable.
"""
import re
from datetime import timedelta
from typing import Dict, Any, List, Optional

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from app.services.journey_activities import (
        execute_tool_activity,
        handle_step_error_activity,
    )
    from app.services.manifest_event_activities import emit_manifest_event

ACTIVITY_RETRY_POLICY = RetryPolicy(
    maximum_attempts=3,
    initial_interval=timedelta(seconds=1.0),
    backoff_coefficient=2.0,
    maximum_interval=timedelta(seconds=60.0),
)
EMIT_TIMEOUT = timedelta(seconds=5)


@workflow.defn(name="JourneyWorkflow")
class JourneyWorkflow:
    approval_signal: Optional[Dict[str, Any]] = None

    @workflow.signal
    async def human_approval_signal(self, *args, **kwargs):
        """
        Signal handler for human approval decisions.
        
        Accepts signals in multiple formats:
        1. Dictionary: {"decision": "approved", "approved_by": "user", "comment": "..."}
        2. Dictionary with boolean: {"decision": true} -> "approved", {"decision": false} -> "rejected"
        3. Positional args: (decision, approved_by, comment)
        4. Keyword args: decision="approved", approved_by="user", comment="..."
        """
        # Handle different input formats
        decision = None
        approved_by = "user"
        comment = ""
        
        # Check if first arg is a dict (UI sends JSON as dict)
        if args and isinstance(args[0], dict):
            signal_data = args[0]
            decision = signal_data.get("decision")
            approved_by = signal_data.get("approved_by", "user")
            comment = signal_data.get("comment", "")
        # Check if kwargs has decision (keyword args)
        elif "decision" in kwargs:
            decision = kwargs.get("decision")
            approved_by = kwargs.get("approved_by", "user")
            comment = kwargs.get("comment", "")
        # Check if first arg is a string (positional args)
        elif args and isinstance(args[0], str):
            decision = args[0]
            approved_by = args[1] if len(args) > 1 else "user"
            comment = args[2] if len(args) > 2 else ""
        else:
            workflow.logger.error(f"Invalid signal format: args={args}, kwargs={kwargs}")
            decision = "rejected"  # Default to rejected on error
        
        # Handle boolean values: true -> "approved", false -> "rejected"
        if isinstance(decision, bool):
            decision = "approved" if decision else "rejected"
            workflow.logger.info(f"Converted boolean decision {decision} to string")
        
        workflow.logger.info(f"Received approval signal: decision={decision}, approved_by={approved_by}, comment={comment}")
        
        # Validate decision value
        if not decision:
            workflow.logger.error("No decision value provided in signal")
            decision = "rejected"
        
        # Determine status based on decision
        if decision == "approved":
            status = "approved"
        elif decision == "rejected":
            status = "rejected"
        elif decision == "timeout":
            status = "timeout"
        else:
            # Unknown decision, treat as rejected
            status = "rejected"
            workflow.logger.warning(f"Unknown decision value: {decision}, treating as rejected")
        
        self.approval_signal = {
            "decision": decision,
            "approved_by": approved_by,
            "comment": comment,
            "status": status
        }
        workflow.logger.info(f"Set approval_signal: {self.approval_signal}")

    @workflow.run
    async def run(
        self,
        compiled_journey: Dict[str, Any],
        tenant_id: Optional[str] = None,
        trace_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        wi = workflow.info()
        workflow_run_id = f"{wi.workflow_id}-{wi.run_id}"
        journey_id = compiled_journey.get("id", "unknown")
        tenant_id = tenant_id or "default"
        trace_id = trace_id or workflow_run_id
        correlation_ids = {
            "tenant_id": tenant_id,
            "journey_id": journey_id,
            "workflow_run_id": workflow_run_id,
            "trace_id": trace_id,
        }
        journey_type = compiled_journey.get("type")
        entry_step_id = compiled_journey.get("entry_step_id")
        steps_by_id = compiled_journey.get("steps_by_id", {})
        edges = compiled_journey.get("edges", [])
        
        workflow.logger.info(f"Starting journey workflow: {compiled_journey.get('id')} (type={journey_type}, tenant={tenant_id})")
        
        if not entry_step_id:
            raise ValueError("No entry step defined in journey")
        edge_map: Dict[str, List[Dict[str, Any]]] = {}
        for e in edges:
            s = e.get("source")
            if s not in edge_map:
                edge_map[s] = []
            edge_map[s].append(e)
        executed_steps: Dict[str, Any] = {}

        # Prepare metadata from compiled_journey if available
        metadata = compiled_journey.get("metadata")
        if metadata and isinstance(metadata, dict):
            metadata = {str(k): str(v) for k, v in metadata.items()}
        else:
            metadata = None
        
        await workflow.execute_activity(
            emit_manifest_event,
            args=[
                correlation_ids,
                "journey.started",
                journey_type,
                {
                    "plan_name": compiled_journey.get("name"),
                    "plan_description": compiled_journey.get("description") or "",
                    "step_count": len(steps_by_id),
                    "entry_step_id": entry_step_id,
                    "journey_version": compiled_journey.get("version"),
                    "metadata": metadata,
                },
            ],
            start_to_close_timeout=EMIT_TIMEOUT,
        )
        workflow_start_time = workflow.now()
        try:
            result = await self._execute_step_recursive(
                entry_step_id, steps_by_id, edge_map, compiled_journey, executed_steps, correlation_ids, journey_type
            )
            workflow_end_time = workflow.now()
            total_ms = (workflow_end_time - workflow_start_time).total_seconds() * 1000
            # Prepare final_result as a string map
            final_result_map = None
            if result and isinstance(result, dict):
                final_result_map = {str(k): str(v) for k, v in result.items()}
            await workflow.execute_activity(
                emit_manifest_event,
                args=[
                    correlation_ids,
                    "journey.completed",
                    journey_type,
                    {
                        "total_duration_ms": total_ms,
                        "steps_completed": len(executed_steps),
                        "executed_step_ids": list(executed_steps.keys()),
                        "final_result": final_result_map,
                    },
                ],
                start_to_close_timeout=EMIT_TIMEOUT,
            )
            return {"status": "completed", "journey_id": journey_id, "executed_steps": list(executed_steps.keys()), "final_result": result}
        except Exception as e:
            workflow_end_time = workflow.now()
            total_ms = (workflow_end_time - workflow_start_time).total_seconds() * 1000
            # Try to extract failed_step_id from exception context
            failed_step_id = None
            error_type = type(e).__name__
            # Check if exception has step_id in its attributes or message
            if hasattr(e, "step_id"):
                failed_step_id = str(e.step_id)
            elif hasattr(e, "args") and len(e.args) > 0:
                # Try to extract from error message if it contains step_id
                error_msg = str(e.args[0])
                # Look for patterns like "Step {step_id}" or "step_id={step_id}"
                step_match = re.search(r"step[_\s]*id[=:]\s*([^\s,)]+)", error_msg, re.IGNORECASE)
                if step_match:
                    failed_step_id = step_match.group(1)
            
            await workflow.execute_activity(
                emit_manifest_event,
                args=[
                    correlation_ids,
                    "journey.failed",
                    journey_type,
                    {
                        "error_message": str(e),
                        "failed_step_id": failed_step_id,
                        "steps_completed_before_failure": len(executed_steps),
                        "executed_step_ids": list(executed_steps.keys()),
                        "error_type": error_type,
                    },
                ],
                start_to_close_timeout=EMIT_TIMEOUT,
            )
            raise

    async def _execute_step_recursive(
        self,
        step_id: str,
        steps_by_id: Dict[str, Any],
        edge_map: Dict[str, List[Dict[str, Any]]],
        compiled_journey: Dict[str, Any],
        executed_steps: Dict[str, Any],
        correlation_ids: Dict[str, str],
        journey_type: Optional[str],
    ) -> Dict[str, Any]:
        # Prevent infinite loops
        if step_id in executed_steps:
            workflow.logger.warning(f"Step {step_id} already executed, skipping")
            return executed_steps[step_id]
        
        step = steps_by_id.get(step_id)
        if not step:
            raise ValueError(f"Step {step_id} not found in journey")
        
        workflow.logger.info(f"Executing step: {step_id} ({step.get('name')})")
        
        step_kind = step.get("kind", "task")
        step_index = len(executed_steps)
        action = step.get("tool") or step.get("kind") or "task"
        tool = step.get("tool")
        tool_params = step.get("params", {})
        # Convert tool_params to string map for Avro
        tool_params_map = {str(k): str(v) for k, v in tool_params.items()} if tool_params else None
        await workflow.execute_activity(
            emit_manifest_event,
            args=[
                correlation_ids,
                "step.started",
                journey_type,
                {
                    "step_id": step_id,
                    "step_name": step.get("name") or "",
                    "action": action,
                    "step_index": step_index,
                    "tool": tool,
                    "tool_params": tool_params_map,
                    "step_kind": step_kind,
                },
            ],
            start_to_close_timeout=EMIT_TIMEOUT,
        )
        start = workflow.now()
        if step_kind == "human":
            step_result = await self._execute_human_step(step, step_id)
        elif step.get("loop"):
            step_result = await self._execute_loop_step(step, step_id, steps_by_id, edge_map, compiled_journey, executed_steps)
        else:
            step_result = await self._execute_task_step(step, step_id)
        end = workflow.now()
        duration_ms = (end - start).total_seconds() * 1000
        
        # Determine next step info before emitting events (needed for both success and failure)
        next_step_info = await self._determine_next_step(step_id, step_result, edge_map)
        next_step_id = next_step_info.get("next_step_id")
        edge_condition = next_step_info.get("edge_condition")
        
        # Prepare tool_params as string map
        tool_params = step.get("params", {})
        tool_params_map = {str(k): str(v) for k, v in tool_params.items()} if tool_params else None
        
        if step_result.get("status") in ("failed", "error_handled") or step_result.get("error"):
            # Extract error type from exception if available
            error_type = None
            error_msg = step_result.get("error", "")
            if hasattr(step_result, "error_type"):
                error_type = step_result.error_type
            elif error_msg:
                # Try to extract error type from error message or exception class
                if "Exception" in error_msg or "Error" in error_msg:
                    # Try to find exception class name in error message
                    parts = error_msg.split(":")
                    if len(parts) > 0:
                        error_type = parts[0].strip()
            
            await workflow.execute_activity(
                emit_manifest_event,
                args=[
                    correlation_ids,
                    "step.failed",
                    journey_type,
                    {
                        "step_id": step_id,
                        "step_name": step.get("name") or "",
                        "action": action,
                        "error_message": error_msg,
                        "tool": tool,
                        "tool_params": tool_params_map,
                        "step_index": step_index,
                        "duration_ms": duration_ms,
                        "error_type": error_type,
                    },
                ],
                start_to_close_timeout=EMIT_TIMEOUT,
            )
        else:
            res = dict(step_result.get("data") or {})
            if step_result.get("output") is not None:
                res["output"] = str(step_result.get("output"))
            res.setdefault("status", str(step_result.get("status", "")))
            if "decision" in step_result:
                res["decision"] = str(step_result.get("decision", ""))
                res["approved_by"] = str(step_result.get("approved_by", ""))
            if "iterations" in step_result:
                res["iterations"] = str(step_result.get("iterations", ""))
            res = {str(k): str(v) for k, v in res.items()}
            
            await workflow.execute_activity(
                emit_manifest_event,
                args=[
                    correlation_ids,
                    "step.completed",
                    journey_type,
                    {
                        "step_id": step_id,
                        "step_name": step.get("name") or "",
                        "action": action,
                        "step_index": step_index,
                        "duration_ms": duration_ms,
                        "result": res,
                        "tool": tool,
                        "tool_params": tool_params_map,
                        "next_step_id": next_step_id,
                        "edge_condition": edge_condition,
                    },
                ],
                start_to_close_timeout=EMIT_TIMEOUT,
            )
        executed_steps[step_id] = step_result
        if next_step_id:
            await self._execute_step_recursive(
                next_step_id, steps_by_id, edge_map, compiled_journey, executed_steps, correlation_ids, journey_type
            )
        return step_result

    async def _execute_task_step(self, step: Dict[str, Any], step_id: str) -> Dict[str, Any]:
        """Execute a regular task step."""
        tool = step.get("tool")
        params = step.get("params", {})
        
        if not tool:
            workflow.logger.warning(f"Step {step_id} has no tool, skipping")
            return {"status": "skipped", "step_id": step_id}
        
        try:
            result = await workflow.execute_activity(
                execute_tool_activity,
                args=(tool, params),
                start_to_close_timeout=timedelta(seconds=300),
                retry_policy=ACTIVITY_RETRY_POLICY,
            )
            return {
                "status": result.get("status", "unknown"),
                "step_id": step_id,
                "output": result.get("output"),
                "data": result.get("data", {})
            }
        except Exception as e:
            workflow.logger.error(f"Error executing step {step_id}: {e}")
            # Check for error handler
            on_error = step.get("on_error")
            if on_error:
                await workflow.execute_activity(
                    handle_step_error_activity,
                    args=(step_id, str(e), on_error),
                    start_to_close_timeout=timedelta(seconds=60),
                    retry_policy=ACTIVITY_RETRY_POLICY,
                )
            return {"status": "failed", "step_id": step_id, "error": str(e)}

    async def _execute_human_step(self, step: Dict[str, Any], step_id: str) -> Dict[str, Any]:
        """Execute a human-in-the-loop step."""
        # Handle both formats: step.human config or step with kind="human"
        human_config = step.get("human", {})
        if not human_config and step.get("kind") == "human":
            # Use step metadata as human config
            human_config = {
                "role": step.get("role", "approver"),
                "approvalType": step.get("approvalType", "manual"),
                "formSchema": step.get("formSchema"),
                "timeout": step.get("timeout", "1m")  # Default to 1 minute
            }
        
        role = human_config.get("role", "approver")
        approval_type = human_config.get("approvalType", "manual")
        form_schema = human_config.get("formSchema")
        timeout_str = human_config.get("timeout", "1m")  # Default to 1 minute
        
        # Parse timeout (simplified - assumes format like "1h", "30m", etc.)
        timeout_seconds = 60  # Default 1 minute
        if isinstance(timeout_str, str):
            if timeout_str.endswith("h"):
                timeout_seconds = int(timeout_str[:-1] or "1") * 3600
            elif timeout_str.endswith("m"):
                timeout_seconds = int(timeout_str[:-1] or "1") * 60
            elif timeout_str.endswith("s"):
                timeout_seconds = int(timeout_str[:-1] or "60")
        
        workflow.logger.info(f"Waiting for human approval: step={step_id}, role={role}, type={approval_type}")
        workflow.logger.info(f"  → Send signal via Temporal UI or CLI to approve/reject")
        workflow.logger.info(f"  → Signal name: human_approval_signal")
        workflow.logger.info(f"  → Parameters: decision='approved' or 'rejected', approved_by='your-name'")
        
        # Reset signal state
        self.approval_signal = None
        
        # Wait for signal with timeout
        # Use a loop that checks for signal and sleeps, with timeout tracking
        check_interval = 1  # Check every 1 second
        max_iterations = max(1, timeout_seconds // check_interval)
        iteration = 0
        
        while self.approval_signal is None and iteration < max_iterations:
            # Sleep for a short interval before checking again
            await workflow.sleep(timedelta(seconds=check_interval))
            iteration += 1
        
        if self.approval_signal is None:
            # Timeout - no approval received
            workflow.logger.warning(f"Approval timeout for step {step_id} after {timeout_seconds}s")
            approval_result = {
                "status": "timeout",
                "decision": "timeout",
                "approved_by": None,
                "comment": f"Timeout after {timeout_seconds}s"
            }
        else:
            # Signal received
            approval_result = self.approval_signal
            workflow.logger.info(f"Approval received: {approval_result}")
        
        # Ensure decision is always set
        decision = approval_result.get("decision")
        if decision is None:
            workflow.logger.error(f"WARNING: approval_result has no 'decision' field! approval_result={approval_result}")
            decision = "timeout"  # Fallback to timeout if decision is missing
        
        result = {
            "status": approval_result.get("status", "pending"),
            "step_id": step_id,
            "decision": decision,
            "approved_by": approval_result.get("approved_by")
        }
        workflow.logger.info(f"Returning human step result: {result}")
        return result

    async def _execute_loop_step(
        self,
        step: Dict[str, Any],
        step_id: str,
        steps_by_id: Dict[str, Any],
        edge_map: Dict[str, List[Dict[str, Any]]],
        compiled_journey: Dict[str, Any],
        executed_steps: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Execute a step with loop configuration."""
        loop_config = step.get("loop", {})
        mode = loop_config.get("mode", "while")
        max_iterations = loop_config.get("maxIterations", 1)
        condition = loop_config.get("condition")
        collection = loop_config.get("collection")
        
        iteration = 0
        results = []
        
        if mode == "while":
            # While loop: execute until condition is false or max iterations
            while iteration < max_iterations:
                iteration += 1
                workflow.logger.info(f"Loop iteration {iteration}/{max_iterations} for step {step_id}")
                
                # Execute the step
                step_result = await self._execute_task_step(step, f"{step_id}_iter_{iteration}")
                results.append(step_result)
                
                # Check condition (simplified - in real implementation would evaluate condition)
                if step_result.get("status") == "success":
                    break
                
                # Small delay between iterations
                await workflow.sleep(timedelta(seconds=0.1))
        
        elif mode == "forEach":
            # ForEach loop: iterate over collection
            # In real implementation, would get collection from workflow state
            items = []  # Placeholder
            for item in items[:max_iterations]:
                iteration += 1
                workflow.logger.info(f"Loop iteration {iteration}/{max_iterations} for step {step_id} (forEach)")
                step_result = await self._execute_task_step(step, f"{step_id}_iter_{iteration}")
                results.append(step_result)
        
        return {
            "status": "completed",
            "step_id": step_id,
            "iterations": iteration,
            "results": results
        }

    async def _determine_next_step(
        self, current_step_id: str, step_result: Dict[str, Any], edge_map: Dict[str, List[Dict[str, Any]]]
    ) -> Dict[str, Optional[str]]:
        """
        Determine the next step based on current step result and edges.
        
        Args:
            current_step_id: Current step ID
            step_result: Result from current step execution
            edge_map: Map of step ID to outgoing edges
            
        Returns:
            Dict with "next_step_id" and "edge_condition" keys, or {"next_step_id": None, "edge_condition": None} if no next step
        """
        edges = edge_map.get(current_step_id, [])
        if not edges:
            return {"next_step_id": None, "edge_condition": None}
        
        step_status = step_result.get("status", "unknown")
        decision = step_result.get("decision")
        
        workflow.logger.info(f"Determining next step for {current_step_id}: status={step_status}, decision={decision}")
        workflow.logger.info(f"  Full step_result: {step_result}")
        workflow.logger.info(f"  Available edges: {[(e.get('condition'), e.get('target'), e.get('label')) for e in edges]}")
        
        # Find matching edge based on condition
        # Process specific conditions first (approved, rejected, timeout), then fallback, then default
        matched_edge = None
        
        # First pass: Check specific conditions (approved, rejected, timeout)
        for edge in edges:
            condition = edge.get("condition", "default")
            
            # Match specific conditions
            if condition == "approved" and decision == "approved":
                matched_edge = edge
                workflow.logger.info(f"  → Matched condition 'approved' → {edge.get('target')}")
                break
            elif condition == "rejected" and decision == "rejected":
                matched_edge = edge
                workflow.logger.info(f"  → Matched condition 'rejected' → {edge.get('target')}")
                break
            elif condition == "timeout" and decision == "timeout":
                matched_edge = edge
                workflow.logger.info(f"  → Matched condition 'timeout' → {edge.get('target')}")
                break
            elif condition == "success" and step_status == "success":
                matched_edge = edge
                workflow.logger.info(f"  → Matched condition 'success' → {edge.get('target')}")
                break
            elif condition == "failure" and step_status == "failed":
                matched_edge = edge
                workflow.logger.info(f"  → Matched condition 'failure' → {edge.get('target')}")
                break
            elif condition == "error" and step_status == "failed":
                matched_edge = edge
                workflow.logger.info(f"  → Matched condition 'error' → {edge.get('target')}")
                break
        
        # Second pass: Check fallback conditions (timeout_or_rejection) only if no specific match
        if not matched_edge:
            for edge in edges:
                condition = edge.get("condition", "default")
                if condition == "timeout_or_rejection":
                    # Match if decision is timeout, rejected, or None/unexpected (treat as fallback)
                    if decision == "timeout" or decision == "rejected" or decision is None:
                        matched_edge = edge
                        workflow.logger.info(f"  → Matched fallback condition 'timeout_or_rejection' (decision={decision}) → {edge.get('target')}")
                        break
        
        # Third pass: Check default condition if no other match
        if not matched_edge:
            for edge in edges:
                condition = edge.get("condition", "default")
                if condition == "default":
                    matched_edge = edge
                    workflow.logger.info(f"  → Matched default condition → {edge.get('target')}")
                    break
        
        if matched_edge:
            return {
                "next_step_id": matched_edge.get("target"),
                "edge_condition": matched_edge.get("condition", "default")
            }
        
        workflow.logger.warning(f"  → No matching edge found for {current_step_id}")
        return {"next_step_id": None, "edge_condition": None}

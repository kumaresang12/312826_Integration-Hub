"""
Temporal Activities Implementation
Step execution activity for dynamic plan execution
"""
import asyncio
import time
from datetime import datetime
from typing import Dict, Any, Optional
from temporalio import activity
from temporalio.common import RetryPolicy

from app.services.mcp_client import art_client, genwizard_client, synops_client
from app.core.config import settings


class StepExecutionActivity:
    """Generic step execution activity - routes by action type"""
    
    @activity.defn
    async def execute_step(
        self,
        step: Dict[str, Any],
        step_index: int,
        previous_results: Dict[str, Any],
        correlation_ids: Dict[str, str]
    ) -> Dict[str, Any]:
        """
        Execute a single step from the plan.
        
        Args:
            step: Step object with id, name, description, action, config
            step_index: Zero-based index of step in plan
            previous_results: Results from previous steps (keyed by step_id)
            correlation_ids: Correlation IDs dict (tenant_id, journey_id, workflow_run_id, trace_id)
        
        Returns:
            Step execution result with status, duration, and result data
        """
        step_id = step.get("id", f"step{step_index}")
        step_name = step.get("name", f"Step {step_index + 1}")
        action = step.get("action", "unknown")
        config = step.get("config", {})
        
        activity.logger.info(
            f"Executing step {step_id} ({step_name}) with action '{action}'"
        )
        
        start_time = time.time()
        
        try:
            # Execute action based on step action type
            result = await StepExecutionActivity._execute_action(
                action=action,
                step=step,
                config=config,
                previous_results=previous_results
            )
            
            # Apply delay from config if present
            delay = config.get("delay", 0.0)
            if delay > 0:
                await asyncio.sleep(delay)
            
            # Calculate duration
            end_time = time.time()
            duration_ms = (end_time - start_time) * 1000
            
            activity.logger.info(f"Step {step_id} completed in {duration_ms:.2f}ms")
            
            return {
                "step_id": step_id,
                "step_name": step_name,
                "action": action,
                "status": "completed",
                "result": result,
                "duration_ms": duration_ms,
                "correlation_ids": correlation_ids
            }
            
        except Exception as e:
            end_time = time.time()
            duration_ms = (end_time - start_time) * 1000
            error_message = str(e)
            
            activity.logger.error(f"Step {step_id} failed: {error_message}")
            raise
    
    @staticmethod
    async def _execute_action(
        action: str,
        step: Dict[str, Any],
        config: Dict[str, Any],
        previous_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Execute action based on action type.
        
        Supported actions:
        - initialize: Initialize the pipeline
        - load: Load data from source
        - transform: Transform and clean data
        - validate: Validate data
        - save: Save results to destination
        """
        action_lower = action.lower()
        
        if action_lower == "initialize":
            return await StepExecutionActivity._action_initialize(step, config, previous_results)
        elif action_lower == "load":
            return await StepExecutionActivity._action_load(step, config, previous_results)
        elif action_lower == "transform":
            return await StepExecutionActivity._action_transform(step, config, previous_results)
        elif action_lower == "validate":
            return await StepExecutionActivity._action_validate(step, config, previous_results)
        elif action_lower == "save":
            return await StepExecutionActivity._action_save(step, config, previous_results)
        else:
            raise ValueError(f"Unknown action type: {action}")
    
    @staticmethod
    async def _action_initialize(
        step: Dict[str, Any],
        config: Dict[str, Any],
        previous_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Initialize action - sets up the pipeline"""
        await asyncio.sleep(0.1)  # Simulate work
        return {
            "initialized": True,
            "pipeline_id": f"pipeline-{step.get('id', 'unknown')}",
            "timestamp": time.time()
        }
    
    @staticmethod
    async def _action_load(
        step: Dict[str, Any],
        config: Dict[str, Any],
        previous_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Load action - loads data from source"""
        await asyncio.sleep(0.1)  # Simulate work
        return {
            "loaded": True,
            "record_count": 1000,
            "source": "mock_source",
            "timestamp": time.time()
        }
    
    @staticmethod
    async def _action_transform(
        step: Dict[str, Any],
        config: Dict[str, Any],
        previous_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Transform action - transforms and cleans data"""
        await asyncio.sleep(0.1)  # Simulate work
        record_count = previous_results.get("step2", {}).get("result", {}).get("record_count", 0)
        return {
            "transformed": True,
            "record_count": record_count,
            "transformations_applied": ["clean", "normalize", "enrich"],
            "timestamp": time.time()
        }
    
    @staticmethod
    async def _action_validate(
        step: Dict[str, Any],
        config: Dict[str, Any],
        previous_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate action - validates transformed data"""
        await asyncio.sleep(0.1)  # Simulate work
        record_count = previous_results.get("step3", {}).get("result", {}).get("record_count", 0)
        return {
            "validated": True,
            "record_count": record_count,
            "validation_passed": True,
            "errors_found": 0,
            "timestamp": time.time()
        }
    
    @staticmethod
    async def _action_save(
        step: Dict[str, Any],
        config: Dict[str, Any],
        previous_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Save action - saves processed data to destination"""
        await asyncio.sleep(0.1)  # Simulate work
        record_count = previous_results.get("step4", {}).get("result", {}).get("record_count", 0)
        return {
            "saved": True,
            "record_count": record_count,
            "destination": "mock_destination",
            "file_path": "/mock/path/output.json",
            "timestamp": time.time()
        }


# Legacy activities kept for reference (can be removed if not needed)
class ToolActivity:
    """Tool step: ART service for workflow generation (legacy)"""
    
    @activity.defn
    async def generate_workflow(
        self,
        user_input: str,
        workflow_type: str = "custom"
    ) -> Dict[str, Any]:
        """Generate workflow structure using ART service (legacy)"""
        activity.logger.info(f"Tool activity: Generating workflow for type {workflow_type}")
        
        try:
            result = await art_client.generate_workflow(
                reasoning=user_input,
                workflow_type=workflow_type
            )
            
            activity.logger.info(f"Tool activity completed: {result.get('name', 'N/A')}")
            return result
            
        except Exception as e:
            activity.logger.error(f"Tool activity failed: {e}")
            raise


class ConnectorActivity:
    """Connector step: GenWizard service for code generation (legacy)"""
    
    @activity.defn
    async def generate_implementation(
        self,
        workflow: Dict[str, Any],
        session_id: str
    ) -> Dict[str, Any]:
        """Generate implementation code using GenWizard service (legacy)"""
        activity.logger.info(f"Connector activity: Generating implementation for session {session_id}")
        
        try:
            implementation_plan = await genwizard_client.generate_implementation_plan(
                workflow=workflow
            )
            
            artifacts = await genwizard_client.download_artifacts(
                implementation_plan=implementation_plan,
                session_id=session_id,
                backend_url=settings.BACKEND_URL if hasattr(settings, 'BACKEND_URL') else None
            )
            
            activity.logger.info(f"Connector activity completed: {artifacts.get('fileCount', 0)} files")
            
            return {
                "implementation_plan": implementation_plan,
                "artifacts": artifacts,
            }
            
        except Exception as e:
            activity.logger.error(f"Connector activity failed: {e}")
            raise


class AggregateActivity:
    """Aggregate step: SynOps service for execution simulation (legacy)"""
    
    @activity.defn
    async def simulate_execution(
        self,
        session_id: str,
        tenant_id: str,
        connector_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Simulate execution using SynOps service (legacy)"""
        activity.logger.info(
            f"Aggregate activity: Simulating execution for tenant {tenant_id}, session {session_id}"
        )
        
        try:
            artifacts_path = session_id
            
            callback_url = f"{settings.BACKEND_URL}/events/callback?tenant_id={tenant_id}"
            
            result = await synops_client.simulate_execution(
                artefacts_path=artifacts_path,
                session_id=session_id,
                callback_url=callback_url,
                failure_probability=None
            )
            
            activity.logger.info(f"Aggregate activity completed: runId {result.get('runId', 'N/A')}")
            
            return result
            
        except Exception as e:
            activity.logger.error(f"Aggregate activity failed: {e}")
            raise

"""
Test plan execution workflow
"""
import asyncio
import logging
import sys
import uuid
from pathlib import Path

# Add backend directory to Python path
backend_dir = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_dir))

from app.services.temporal_client import TemporalWorkflowClient
from app.templates.plan_templates import get_data_processing_template

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_plan_execution():
    """Test plan execution workflow"""
    # Create plan from template
    plan = get_data_processing_template(
        name="Test Data Processing Journey",
        description="Test journey for plan execution",
    )
    
    logger.info(f"Created plan with {len(plan['steps'])} steps")
    
    # Create client
    client = TemporalWorkflowClient(
        temporal_host="localhost",
        temporal_port=7233,
        namespace="default"
    )
    
    # Generate unique IDs for this test run
    unique_id = uuid.uuid4().hex[:8]
    session_id = f"test-session-{unique_id}"
    journey_id = f"test-journey-{unique_id}"
    trace_id = f"test-trace-{unique_id}"
    
    try:
        # Start workflow (use "default" tenant to match worker's task queue)
        workflow_id = await client.start_plan_execution(
            plan=plan,
            session_id=session_id,
            tenant_id="default",  # Match worker's task queue: skyhigh-tasks-default
            journey_id=journey_id,
            trace_id=trace_id
        )
        
        logger.info(f"Started workflow: {workflow_id}")
        
        # Wait for result
        result = await client.get_workflow_result(
            workflow_id=workflow_id,
            timeout=60.0
        )
        
        logger.info(f"Workflow completed: {result.get('status')}")
        logger.info(f"Steps completed: {result.get('steps_completed')}")
        logger.info(f"Total duration: {result.get('total_duration_ms'):.2f}ms")
        
        # Verify correlation IDs
        corr_ids = result.get('correlation_ids', {})
        assert corr_ids.get('tenant_id') == "default"
        assert corr_ids.get('journey_id') == journey_id
        assert corr_ids.get('trace_id') == trace_id
        logger.info("✓ Correlation IDs verified")
        
        # Verify step results
        step_results = result.get('step_results', {})
        assert len(step_results) == len(plan['steps'])
        logger.info(f"✓ All {len(step_results)} steps executed")
        
        for step_id, step_result in step_results.items():
            assert step_result.get('status') == 'completed'
            logger.info(f"  - {step_id}: {step_result.get('action')} completed")
        
        logger.info("✓ Test passed!")
        return result
        
    except Exception as e:
        logger.error(f"Test failed: {e}", exc_info=True)
        raise
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(test_plan_execution())


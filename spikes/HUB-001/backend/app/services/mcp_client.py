"""
Mock MCP Client for Temporal experiment testing
Provides mock implementations of ART, GenWizard, and SynOps clients
"""
from typing import Dict, Any, Optional
import asyncio
from app.templates.plan_templates import get_data_processing_template


class ArtClient:
    """Mock ART client for testing - returns template-based plan schema"""
    
    async def generate_workflow(
        self,
        reasoning: str,
        workflow_type: str = "custom"
    ) -> Dict[str, Any]:
        """
        Generate workflow plan using template-based approach.
        Returns plan schema compatible with Kafka event emission.
        
        Args:
            reasoning: User's requirement/input (used for description)
            workflow_type: Type of workflow (currently uses data processing template)
        
        Returns:
            Plan schema dictionary matching plan_schema.py structure
        """
        await asyncio.sleep(0.1)  # Simulate network delay
        
        # Use template-based generation
        plan = get_data_processing_template(
            name=f"Data Processing Journey - {workflow_type}",
            description=reasoning or "A complete example journey that processes data through multiple steps",
            journey_id=None  # Will be auto-generated
        )
        
        return plan


class GenWizardClient:
    """Mock GenWizard client for testing"""
    
    async def generate_implementation_plan(
        self,
        workflow: Dict[str, Any],
        industry: Optional[str] = None
    ) -> Dict[str, Any]:
        """Mock implementation plan generation"""
        await asyncio.sleep(0.1)  # Simulate network delay
        return {
            "plan_id": "test-plan-123",
            "steps": workflow.get("steps", []),
            "artifacts": [
                {"name": "test_file.py", "type": "python"}
            ]
        }
    
    async def download_artifacts(
        self,
        implementation_plan: Dict[str, Any],
        session_id: Optional[str] = None,
        backend_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """Mock artifact download"""
        await asyncio.sleep(0.1)  # Simulate network delay
        return {
            "fileCount": len(implementation_plan.get("artifacts", [])),
            "files": implementation_plan.get("artifacts", []),
            "session_id": session_id or "test-session"
        }


class SynOpsClient:
    """Mock SynOps client for testing"""
    
    async def simulate_execution(
        self,
        artefacts_path: str,
        session_id: str,
        callback_url: Optional[str] = None,
        failure_probability: Optional[float] = None
    ) -> Dict[str, Any]:
        """Mock execution simulation"""
        await asyncio.sleep(0.5)  # Simulate execution time
        return {
            "runId": f"run-{session_id}",
            "status": "completed",
            "artefactsPath": artefacts_path,
            "sessionId": session_id
        }


# Create singleton instances
art_client = ArtClient()
genwizard_client = GenWizardClient()
synops_client = SynOpsClient()




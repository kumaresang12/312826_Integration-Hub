"""
Plan templates for generating plan schemas
Template-based approach for deterministic, Kafka-ready plans
"""
from typing import Dict, Any, Optional
from datetime import datetime
import uuid


def get_data_processing_template(
    name: str = "Sample Data Processing Journey",
    description: str = "A complete example journey that processes data through multiple steps",
    delays: Optional[Dict[str, float]] = None,
    journey_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Generate a data processing plan template matching the plan schema.
    
    Args:
        name: Name of the journey
        description: Description of the journey
        delays: Optional dict mapping step IDs to delay values
        journey_id: Optional journey ID (auto-generated if not provided)
    
    Returns:
        Plan schema dictionary
    """
    if delays is None:
        delays = {
            "step1": 1.0,
            "step2": 1.5,
            "step3": 2.0,
            "step4": 1.0,
            "step5": 1.5,
        }
    
    if journey_id is None:
        journey_id = f"journey-{uuid.uuid4().hex[:8]}"
    
    return {
        "name": name,
        "description": description,
        "journey_id": journey_id,
        "steps": [
            {
                "id": "step1",
                "name": "Step 1: Initialize",
                "description": "Initialize the data processing pipeline",
                "action": "initialize",
                "config": {
                    "delay": delays.get("step1", 1.0)
                }
            },
            {
                "id": "step2",
                "name": "Step 2: Load Data",
                "description": "Load data from source",
                "action": "load",
                "config": {
                    "delay": delays.get("step2", 1.5)
                }
            },
            {
                "id": "step3",
                "name": "Step 3: Transform Data",
                "description": "Transform and clean the data",
                "action": "transform",
                "config": {
                    "delay": delays.get("step3", 2.0)
                }
            },
            {
                "id": "step4",
                "name": "Step 4: Validate Data",
                "description": "Validate transformed data",
                "action": "validate",
                "config": {
                    "delay": delays.get("step4", 1.0)
                }
            },
            {
                "id": "step5",
                "name": "Step 5: Save Results",
                "description": "Save processed data to destination",
                "action": "save",
                "config": {
                    "delay": delays.get("step5", 1.5)
                }
            }
        ],
        "metadata": {
            "version": "1.0",
            "author": "Test User",
            "created": datetime.utcnow().strftime("%Y-%m-%d"),
            "schema_version": "1.0"
        }
    }





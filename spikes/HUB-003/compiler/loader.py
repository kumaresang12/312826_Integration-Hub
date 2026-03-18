"""
Load journey manifests from files and detect journey type.
"""

import json
from pathlib import Path
from typing import Dict, Any, Literal
from compiler.models import JourneyManifest


def load_manifest(file_path: str | Path) -> Dict[str, Any]:
    """
    Load a journey manifest from a JSON file.
    
    Args:
        file_path: Path to the manifest JSON file
        
    Returns:
        Parsed JSON as dictionary
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Manifest file not found: {path}")
    
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def detect_journey_type(manifest: Dict[str, Any]) -> Literal["linear", "branching", "looping", "hitl"]:
    """
    Detect the journey type from a manifest.
    
    Args:
        manifest: Parsed manifest dictionary
        
    Returns:
        Journey type string
    """
    journey_type = manifest.get("type")
    if journey_type not in ["linear", "branching", "looping", "hitl"]:
        raise ValueError(f"Invalid journey type: {journey_type}")
    return journey_type


def get_schema_path(journey_type: str, schemas_dir: Path) -> Path:
    """
    Get the path to the appropriate JSON Schema file for a journey type.
    
    Args:
        journey_type: Journey type (linear, branching, looping, hitl)
        schemas_dir: Directory containing schema files
        
    Returns:
        Path to the schema file
    """
    schema_file = f"journey.{journey_type}.schema.json"
    schema_path = schemas_dir / schema_file
    if not schema_path.exists():
        raise FileNotFoundError(f"Schema file not found: {schema_path}")
    return schema_path


def load_and_parse_manifest(file_path: str | Path) -> JourneyManifest:
    """
    Load a manifest file and parse it into a JourneyManifest model.
    
    Args:
        file_path: Path to the manifest JSON file
        
    Returns:
        Parsed JourneyManifest
    """
    manifest_dict = load_manifest(file_path)
    return JourneyManifest.model_validate(manifest_dict)
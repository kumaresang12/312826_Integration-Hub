"""
JSON Schema validation for journey manifests.
"""

import json
from pathlib import Path
from typing import Dict, Any, List, Tuple
import jsonschema
from jsonschema import Draft202012Validator, RefResolver
from compiler.loader import detect_journey_type, get_schema_path, load_manifest


class ValidationError(Exception):
    """Raised when manifest validation fails."""
    pass


def validate_manifest(manifest_path: str | Path, schemas_dir: Path | None = None) -> Tuple[bool, List[str]]:
    """
    Validate a journey manifest against its JSON Schema.
    
    Args:
        manifest_path: Path to the manifest JSON file
        schemas_dir: Directory containing schema files (defaults to schemas/ relative to manifest)
        
    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    if schemas_dir is None:
        # Default to schemas/ directory relative to project root
        manifest_path_obj = Path(manifest_path)
        schemas_dir = manifest_path_obj.resolve().parent.parent / "schemas"
    
    try:
        manifest = load_manifest(manifest_path)
        journey_type = detect_journey_type(manifest)
        schema_path = get_schema_path(journey_type, schemas_dir)
        
        # Load schema
        with schema_path.open("r", encoding="utf-8") as f:
            schema = json.load(f)
        
        # Load base schema for $ref resolution
        base_schema_path = schemas_dir / "journey.base.schema.json"
        with base_schema_path.open("r", encoding="utf-8") as f:
            base_schema = json.load(f)
        
        # Create resolver for $ref resolution
        # Use the schema directory as the base URI to resolve relative references
        base_uri = f"file://{schemas_dir.resolve().as_uri()}/"
        schema_uri = f"file://{schema_path.resolve().as_uri()}"
        base_schema_uri = f"file://{base_schema_path.resolve().as_uri()}"
        
        resolver = RefResolver(base_uri=base_uri, referrer=schema, store={
            base_schema_uri: base_schema,
            schema_uri: schema
        })
        
        # Validate
        validator = Draft202012Validator(schema, resolver=resolver)
        errors = list(validator.iter_errors(manifest))
        
        if errors:
            error_messages = []
            for error in errors:
                path = ".".join(str(p) for p in error.path)
                error_msg = f"{path}: {error.message}"
                if error.context:
                    for sub_error in error.context:
                        sub_path = ".".join(str(p) for p in sub_error.path)
                        error_msg += f"\n  {sub_path}: {sub_error.message}"
                error_messages.append(error_msg)
            return False, error_messages
        
        return True, []
        
    except Exception as e:
        return False, [f"Validation error: {str(e)}"]


def validate_manifest_strict(manifest_path: str | Path, schemas_dir: Path | None = None):
    """
    Validate a manifest and raise ValidationError if invalid.
    
    Args:
        manifest_path: Path to the manifest JSON file
        schemas_dir: Directory containing schema files
        
    Raises:
        ValidationError: If validation fails
    """
    is_valid, errors = validate_manifest(manifest_path, schemas_dir)
    if not is_valid:
        error_msg = "Manifest validation failed:\n" + "\n".join(f"  - {e}" for e in errors)
        raise ValidationError(error_msg)
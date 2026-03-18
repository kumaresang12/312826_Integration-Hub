"""
Main compiler that validates and normalizes journey manifests.
"""

from pathlib import Path
from typing import List, Dict, Any
from compiler.loader import load_and_parse_manifest
from compiler.validator import validate_manifest_strict, ValidationError
from compiler.models import JourneyManifest, CompiledJourney, JourneyStep, Edge


class CompilationError(Exception):
    """Raised when compilation fails."""
    pass


def check_unique_step_ids(manifest: JourneyManifest) -> List[str]:
    """
    Check that all step IDs are unique.
    
    Returns:
        List of error messages (empty if valid)
    """
    errors = []
    step_ids = [step.id for step in manifest.steps]
    seen = set()
    for step_id in step_ids:
        if step_id in seen:
            errors.append(f"Duplicate step ID: {step_id}")
        seen.add(step_id)
    return errors


def check_step_references(manifest: JourneyManifest) -> List[str]:
    """
    Check that all step references (next, on_error, conditions, etc.) point to valid step IDs.
    
    Returns:
        List of error messages (empty if valid)
    """
    errors = []
    step_ids = {step.id for step in manifest.steps}
    
    for step in manifest.steps:
        # Check 'next' reference
        if step.next and step.next not in step_ids:
            errors.append(f"Step '{step.id}': 'next' references unknown step '{step.next}'")
        
        # Check 'on_error' reference
        if step.on_error and step.on_error not in step_ids:
            errors.append(f"Step '{step.id}': 'on_error' references unknown step '{step.on_error}'")
        
        # Check conditions references
        if step.conditions:
            if step.conditions.on_success and step.conditions.on_success not in step_ids:
                errors.append(f"Step '{step.id}': 'conditions.on_success' references unknown step '{step.conditions.on_success}'")
            if step.conditions.on_failure and step.conditions.on_failure not in step_ids:
                errors.append(f"Step '{step.id}': 'conditions.on_failure' references unknown step '{step.conditions.on_failure}'")
            if step.conditions.switch:
                for switch_case in step.conditions.switch:
                    if "next" in switch_case and switch_case["next"] not in step_ids:
                        errors.append(f"Step '{step.id}': switch case references unknown step '{switch_case['next']}'")
        
        # Check loop references (if any)
        if step.loop:
            # Loops don't typically reference other steps, but check if needed
            pass
        
        # Check human fallback reference
        if step.human and step.human.fallback and step.human.fallback not in step_ids:
            errors.append(f"Step '{step.id}': 'human.fallback' references unknown step '{step.human.fallback}'")
    
    return errors


def check_entry_step(manifest: JourneyManifest) -> List[str]:
    """
    Check that entry step exists (if specified) or can be inferred.
    
    Returns:
        List of error messages (empty if valid)
    """
    errors = []
    step_ids = {step.id for step in manifest.steps}
    
    if manifest.entry:
        if manifest.entry not in step_ids:
            errors.append(f"Entry step '{manifest.entry}' does not exist")
    # If entry not specified, we'll infer it (first step for linear, or need to check for branching/looping)
    
    return errors


def check_loop_constraints(manifest: JourneyManifest) -> List[str]:
    """
    Check loop-specific constraints (e.g., maxIterations must be positive).
    For looping journeys, ensure at least one step has a loop property.
    
    Returns:
        List of error messages (empty if valid)
    """
    errors = []
    
    # For looping journeys, at least one step must have a loop
    if manifest.type == "looping":
        has_loop = any(step.loop is not None for step in manifest.steps)
        if not has_loop:
            errors.append("Looping journey must have at least one step with a 'loop' property")
    
    for step in manifest.steps:
        if step.loop:
            if step.loop.maxIterations < 1:
                errors.append(f"Step '{step.id}': loop.maxIterations must be >= 1, got {step.loop.maxIterations}")
            
            if step.loop.mode == "while" and not step.loop.condition:
                errors.append(f"Step '{step.id}': while loop requires 'condition' field")
            
            if step.loop.mode == "forEach" and not step.loop.collection:
                errors.append(f"Step '{step.id}': forEach loop requires 'collection' field")
    
    return errors


def check_human_step_constraints(manifest: JourneyManifest) -> List[str]:
    """
    Check human-in-the-loop step constraints (required fields).
    
    Returns:
        List of error messages (empty if valid)
    """
    errors = []
    
    for step in manifest.steps:
        if step.kind == "human":
            if not step.human:
                errors.append(f"Step '{step.id}': kind='human' requires 'human' configuration object")
            else:
                if not step.human.role:
                    errors.append(f"Step '{step.id}': human step requires 'role' field")
                if not step.human.approvalType:
                    errors.append(f"Step '{step.id}': human step requires 'approvalType' field")
    
    return errors


def check_unreachable_steps(manifest: JourneyManifest, entry_step_id: str) -> List[str]:
    """
    Check for unreachable steps (steps that cannot be reached from the entry step).
    
    This is a simplified check - for complex graphs, a full DFS/BFS would be needed.
    
    Returns:
        List of unreachable step IDs
    """
    unreachable = []
    step_ids = {step.id for step in manifest.steps}
    reachable = set()
    
    def mark_reachable(step_id: str):
        """Recursively mark steps as reachable."""
        if step_id in reachable or step_id not in step_ids:
            return
        reachable.add(step_id)
        
        step = next((s for s in manifest.steps if s.id == step_id), None)
        if not step:
            return
        
        # Follow all possible transitions
        if step.next:
            mark_reachable(step.next)
        if step.on_error:
            mark_reachable(step.on_error)
        if step.conditions:
            if step.conditions.on_success:
                mark_reachable(step.conditions.on_success)
            if step.conditions.on_failure:
                mark_reachable(step.conditions.on_failure)
            if step.conditions.switch:
                for case in step.conditions.switch:
                    if "next" in case:
                        mark_reachable(case["next"])
        if step.human and step.human.fallback:
            mark_reachable(step.human.fallback)
    
    # Start from entry step
    mark_reachable(entry_step_id)
    
    # Find unreachable steps
    for step_id in step_ids:
        if step_id not in reachable:
            unreachable.append(step_id)
    
    return unreachable


def build_edges(manifest: JourneyManifest) -> List[Edge]:
    """
    Build the edge/transition list from the manifest.
    
    Returns:
        List of Edge objects representing all transitions
    """
    edges = []
    
    for step in manifest.steps:
        # Default next transition
        if step.next:
            edges.append(Edge(
                source=step.id,
                target=step.next,
                condition="default",
                label="next"
            ))
        
        # Error transition
        if step.on_error:
            edges.append(Edge(
                source=step.id,
                target=step.on_error,
                condition="error",
                label="on_error"
            ))
        
        # Conditional transitions
        if step.conditions:
            if step.conditions.on_success:
                edges.append(Edge(
                    source=step.id,
                    target=step.conditions.on_success,
                    condition="success",
                    label="on_success"
                ))
            if step.conditions.on_failure:
                edges.append(Edge(
                    source=step.id,
                    target=step.conditions.on_failure,
                    condition="failure",
                    label="on_failure"
                ))
            if step.conditions.switch:
                for case in step.conditions.switch:
                    edges.append(Edge(
                        source=step.id,
                        target=case["next"],
                        condition=case.get("when", "switch"),
                        label=f"switch: {case.get('when', 'default')}"
                    ))
        
        # Human fallback transition
        if step.human and step.human.fallback:
            edges.append(Edge(
                source=step.id,
                target=step.human.fallback,
                condition="timeout_or_rejection",
                label="fallback"
            ))
    
    return edges


def determine_entry_step(manifest: JourneyManifest) -> str:
    """
    Determine the entry step ID for the journey.
    
    Returns:
        Entry step ID
    """
    if manifest.entry:
        return manifest.entry
    
    # For linear journeys, first step is entry
    if manifest.type == "linear" and manifest.steps:
        return manifest.steps[0].id
    
    # For other types, try to find a step with no incoming edges
    # (simplified - in practice might need more sophisticated analysis)
    if manifest.steps:
        return manifest.steps[0].id
    
    raise ValueError("Cannot determine entry step: no steps in journey")


def compile_journey(manifest_path: str | Path, schemas_dir: Path | None = None) -> CompiledJourney:
    """
    Compile a journey manifest: validate and produce normalized representation.
    
    Args:
        manifest_path: Path to the manifest JSON file
        schemas_dir: Directory containing schema files
        
    Returns:
        CompiledJourney object
        
    Raises:
        CompilationError: If compilation fails
    """
    errors = []
    
    # 1. Validate against JSON Schema
    try:
        validate_manifest_strict(manifest_path, schemas_dir)
    except ValidationError as e:
        raise CompilationError(f"Schema validation failed: {str(e)}")
    
    # 2. Load and parse into Pydantic model
    try:
        manifest = load_and_parse_manifest(manifest_path)
    except Exception as e:
        raise CompilationError(f"Failed to parse manifest: {str(e)}")
    
    # 3. Run semantic checks
    errors.extend(check_unique_step_ids(manifest))
    errors.extend(check_step_references(manifest))
    errors.extend(check_entry_step(manifest))
    errors.extend(check_loop_constraints(manifest))
    errors.extend(check_human_step_constraints(manifest))
    
    if errors:
        error_msg = "Semantic validation failed:\n" + "\n".join(f"  - {e}" for e in errors)
        raise CompilationError(error_msg)
    
    # 4. Determine entry step
    try:
        entry_step_id = determine_entry_step(manifest)
    except Exception as e:
        raise CompilationError(f"Failed to determine entry step: {str(e)}")
    
    # 5. Check for unreachable steps (warning, not error)
    unreachable = check_unreachable_steps(manifest, entry_step_id)
    if unreachable:
        # Log warning but don't fail compilation
        print(f"Warning: Unreachable steps detected: {', '.join(unreachable)}")
    
    # 6. Build normalized representation
    steps_by_id = {step.id: step for step in manifest.steps}
    edges = build_edges(manifest)
    
    compiled = CompiledJourney(
        id=manifest.id,
        name=manifest.name,
        version=manifest.version,
        type=manifest.type,
        description=manifest.description,
        entry_step_id=entry_step_id,
        steps_by_id=steps_by_id,
        edges=edges,
        metadata=manifest.metadata
    )
    
    return compiled
"""
Test script to validate and compile a journey manifest from command-line input.
"""

import sys
import json
import argparse
from pathlib import Path

# Add parent directory to path to import compiler
sys.path.insert(0, str(Path(__file__).parent.parent))

from compiler.validator import validate_manifest, ValidationError
from compiler.compiler import compile_journey, CompilationError


def print_validation_results(is_valid: bool, errors: list):
    """Print validation results in a formatted way."""
    print("\n" + "=" * 60)
    print("VALIDATION RESULTS")
    print("=" * 60)
    
    if is_valid:
        print("✓ Manifest is valid")
    else:
        print("✗ Manifest validation failed")
        print("\nErrors:")
        for i, error in enumerate(errors, 1):
            print(f"  {i}. {error}")
    
    print("=" * 60 + "\n")


def print_compilation_results(compiled):
    """Print compilation results in a formatted way."""
    print("=" * 60)
    print("COMPILATION RESULTS")
    print("=" * 60)
    
    print(f"\nJourney ID: {compiled.id}")
    print(f"Name: {compiled.name}")
    print(f"Version: {compiled.version}")
    print(f"Type: {compiled.type}")
    if compiled.description:
        print(f"Description: {compiled.description}")
    print(f"Entry Step: {compiled.entry_step_id}")
    print(f"Total Steps: {len(compiled.steps_by_id)}")
    print(f"Total Edges: {len(compiled.edges)}")
    
    print("\n" + "-" * 60)
    print("STEPS")
    print("-" * 60)
    for step_id, step in compiled.steps_by_id.items():
        print(f"\n  Step ID: {step_id}")
        print(f"    Name: {step.name}")
        print(f"    Kind: {step.kind}")
        if step.tool:
            print(f"    Tool: {step.tool}")
        if step.params:
            print(f"    Params: {json.dumps(step.params, indent=6)}")
        if step.loop:
            print(f"    Loop: mode={step.loop.mode}, maxIterations={step.loop.maxIterations}")
        if step.human:
            print(f"    Human: role={step.human.role}, approvalType={step.human.approvalType}")
    
    print("\n" + "-" * 60)
    print("EDGES (TRANSITIONS)")
    print("-" * 60)
    if compiled.edges:
        for edge in compiled.edges:
            print(f"\n  {edge.source} --[{edge.label}]--> {edge.target}")
            print(f"    Condition: {edge.condition}")
    else:
        print("  (No edges defined)")
    
    if compiled.metadata:
        print("\n" + "-" * 60)
        print("METADATA")
        print("-" * 60)
        print(f"  {json.dumps(compiled.metadata, indent=2)}")
    
    print("\n" + "=" * 60)


def save_compiled_output(compiled, output_path: Path):
    """Save compiled journey to a JSON file."""
    compiled_dict = {
        "id": compiled.id,
        "name": compiled.name,
        "version": compiled.version,
        "type": compiled.type,
        "description": compiled.description,
        "entry_step_id": compiled.entry_step_id,
        "steps_by_id": {
            step_id: {
                "id": step.id,
                "name": step.name,
                "kind": step.kind,
                "tool": step.tool,
                "params": step.params,
            }
            for step_id, step in compiled.steps_by_id.items()
        },
        "edges": [
            {
                "source": edge.source,
                "target": edge.target,
                "condition": edge.condition,
                "label": edge.label
            }
            for edge in compiled.edges
        ],
        "metadata": compiled.metadata
    }
    
    output_path.write_text(json.dumps(compiled_dict, indent=2), encoding="utf-8")
    print(f"\n✓ Compiled journey saved to: {output_path}")


def main():
    """Main function to validate and compile a manifest."""
    parser = argparse.ArgumentParser(
        description="Validate and compile a journey manifest",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python test_manifest.py manifests/linear_example.json
  python test_manifest.py manifests/branching_example.json --output compiled.json
  python test_manifest.py my_journey.json --schemas-dir ../schemas
        """
    )
    parser.add_argument(
        "manifest",
        type=str,
        help="Path to the journey manifest JSON file"
    )
    parser.add_argument(
        "--schemas-dir",
        type=str,
        default=None,
        help="Directory containing JSON Schema files (default: schemas/ relative to manifest)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output file path to save compiled journey (JSON format). If not specified, only prints to console."
    )
    parser.add_argument(
        "--skip-validation",
        action="store_true",
        help="Skip validation and go straight to compilation (not recommended)"
    )
    
    args = parser.parse_args()
    
    # Resolve manifest path
    manifest_path = Path(args.manifest)
    if not manifest_path.is_absolute():
        # Try relative to current directory, then relative to project root
        if not manifest_path.exists():
            project_root = Path(__file__).parent.parent
            manifest_path = project_root / args.manifest
    
    if not manifest_path.exists():
        print(f"✗ Error: Manifest file not found: {manifest_path}", file=sys.stderr)
        sys.exit(1)
    
    print(f"Processing manifest: {manifest_path}")
    print(f"Working directory: {Path.cwd()}")
    
    schemas_dir = Path(args.schemas_dir) if args.schemas_dir else None
    
    # Step 1: Validate
    if not args.skip_validation:
        print("\n[1/2] Validating manifest...")
        is_valid, errors = validate_manifest(manifest_path, schemas_dir)
        print_validation_results(is_valid, errors)
        
        if not is_valid:
            print("✗ Validation failed. Cannot proceed with compilation.", file=sys.stderr)
            sys.exit(1)
    else:
        print("\n[1/2] Skipping validation (--skip-validation flag set)")
    
    # Step 2: Compile
    print("[2/2] Compiling manifest...")
    try:
        compiled = compile_journey(manifest_path, schemas_dir)
        print_compilation_results(compiled)
        
        # Save to file if output path specified
        if args.output:
            output_path = Path(args.output)
            if not output_path.is_absolute():
                output_path = Path.cwd() / args.output
            save_compiled_output(compiled, output_path)
        
        print("\n✓ Successfully validated and compiled journey manifest!")
        sys.exit(0)
        
    except CompilationError as e:
        print("\n" + "=" * 60)
        print("COMPILATION FAILED")
        print("=" * 60)
        print(f"\n✗ {str(e)}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print("\n" + "=" * 60)
        print("ERROR")
        print("=" * 60)
        print(f"\n✗ Unexpected error: {str(e)}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

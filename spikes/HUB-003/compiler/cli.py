"""
CLI entrypoint for the journey compiler.
"""

import argparse
import json
import sys
from pathlib import Path
from compiler.compiler import compile_journey, CompilationError
from compiler.validator import validate_manifest, ValidationError


def main():
    """Main CLI entrypoint."""
    parser = argparse.ArgumentParser(
        description="Journey Manifest Compiler - Validate and compile journey manifests"
    )
    parser.add_argument(
        "command",
        choices=["compile", "validate"],
        help="Command to execute"
    )
    parser.add_argument(
        "manifest",
        type=str,
        help="Path to journey manifest JSON file"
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
        help="Output file for compiled journey (JSON format). If not specified, prints to stdout."
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty-print JSON output"
    )
    
    args = parser.parse_args()
    
    manifest_path = Path(args.manifest)
    if not manifest_path.exists():
        print(f"Error: Manifest file not found: {manifest_path}", file=sys.stderr)
        sys.exit(1)
    
    schemas_dir = Path(args.schemas_dir) if args.schemas_dir else None
    
    try:
        if args.command == "validate":
            # Just validate
            is_valid, errors = validate_manifest(manifest_path, schemas_dir)
            if is_valid:
                print("✓ Manifest is valid")
                sys.exit(0)
            else:
                print("✗ Manifest validation failed:", file=sys.stderr)
                for error in errors:
                    print(f"  - {error}", file=sys.stderr)
                sys.exit(1)
        
        elif args.command == "compile":
            # Compile
            compiled = compile_journey(manifest_path, schemas_dir)
            
            # Convert to JSON-serializable dict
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
            
            # Output
            output_json = json.dumps(compiled_dict, indent=2 if args.pretty else None)
            
            if args.output:
                output_path = Path(args.output)
                output_path.write_text(output_json, encoding="utf-8")
                print(f"✓ Compiled journey written to: {output_path}")
            else:
                print(output_json)
            
            sys.exit(0)
    
    except CompilationError as e:
        print(f"✗ Compilation failed: {str(e)}", file=sys.stderr)
        sys.exit(1)
    except ValidationError as e:
        print(f"✗ Validation failed: {str(e)}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"✗ Error: {str(e)}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
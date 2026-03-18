"""
Test script to compile all example manifests and print IR.
"""

import sys
import json
from pathlib import Path

# Add parent directory to path to import compiler
sys.path.insert(0, str(Path(__file__).parent.parent))

from compiler.compiler import compile_journey


def test_compile_all():
    """Compile all example manifests and print IR summary."""
    manifests_dir = Path(__file__).parent.parent / "manifests"
    schemas_dir = Path(__file__).parent.parent / "schemas"
    
    manifest_files = [
        "linear_example.json",
        "branching_example.json",
        "looping_example.json",
        "hitl_example.json"
    ]
    
    print("=" * 60)
    print("Compiling Example Manifests")
    print("=" * 60)
    print()
    
    all_passed = True
    
    for manifest_file in manifest_files:
        manifest_path = manifests_dir / manifest_file
        print(f"Compiling: {manifest_file}")
        print("-" * 60)
        
        try:
            compiled = compile_journey(manifest_path, schemas_dir)
            
            print(f"  ID: {compiled.id}")
            print(f"  Name: {compiled.name}")
            print(f"  Type: {compiled.type}")
            print(f"  Entry Step: {compiled.entry_step_id}")
            print(f"  Total Steps: {len(compiled.steps_by_id)}")
            print(f"  Total Edges: {len(compiled.edges)}")
            print()
            print("  Steps:")
            for step_id, step in compiled.steps_by_id.items():
                print(f"    - {step_id}: {step.name} ({step.kind})")
            print()
            print("  Edges:")
            for edge in compiled.edges:
                print(f"    - {edge.source} --[{edge.label}]--> {edge.target}")
            print()
            print("  ✓ Compilation successful")
            
        except Exception as e:
            print(f"  ✗ Compilation failed: {str(e)}")
            all_passed = False
        
        print()
    
    print("=" * 60)
    if all_passed:
        print("✓ All manifests compiled successfully!")
    else:
        print("✗ Some manifests failed compilation")
    print("=" * 60)
    
    return all_passed


if __name__ == "__main__":
    success = test_compile_all()
    sys.exit(0 if success else 1)
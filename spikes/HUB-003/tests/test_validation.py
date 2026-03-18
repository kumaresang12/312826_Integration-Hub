"""
Test script to validate all example manifests.
"""

import sys
from pathlib import Path

# Add parent directory to path to import compiler
sys.path.insert(0, str(Path(__file__).parent.parent))

from compiler.validator import validate_manifest


def test_all_manifests():
    """Validate all example manifests."""
    manifests_dir = Path(__file__).parent.parent / "manifests"
    schemas_dir = Path(__file__).parent.parent / "schemas"
    
    manifest_files = [
        "linear_example.json",
        "branching_example.json",
        "looping_example.json",
        "hitl_example.json"
    ]
    
    print("=" * 60)
    print("Validating Example Manifests")
    print("=" * 60)
    print()
    
    all_passed = True
    
    for manifest_file in manifest_files:
        manifest_path = manifests_dir / manifest_file
        print(f"Testing: {manifest_file}")
        
        is_valid, errors = validate_manifest(manifest_path, schemas_dir)
        
        if is_valid:
            print(f"  ✓ Valid")
        else:
            print(f"  ✗ Invalid")
            for error in errors:
                print(f"    - {error}")
            all_passed = False
        
        print()
    
    print("=" * 60)
    if all_passed:
        print("✓ All manifests are valid!")
    else:
        print("✗ Some manifests failed validation")
    print("=" * 60)
    
    return all_passed


if __name__ == "__main__":
    success = test_all_manifests()
    sys.exit(0 if success else 1)
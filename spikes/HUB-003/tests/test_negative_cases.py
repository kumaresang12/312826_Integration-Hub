"""
Negative test cases: invalid manifests that should fail validation/compilation.
"""

import sys
import json
import tempfile
from pathlib import Path

# Add parent directory to path to import compiler
sys.path.insert(0, str(Path(__file__).parent.parent))

from compiler.validator import validate_manifest
from compiler.compiler import compile_journey, CompilationError


def create_temp_manifest(content: dict) -> Path:
    """Create a temporary manifest file."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(content, f, indent=2)
        return Path(f.name)


def test_duplicate_step_ids():
    """Test that duplicate step IDs are caught."""
    print("Test: Duplicate step IDs")
    manifest = {
        "id": "test-001",
        "name": "Test Journey",
        "version": "1.0.0",
        "type": "linear",
        "steps": [
            {"id": "step1", "name": "Step 1", "kind": "task"},
            {"id": "step1", "name": "Step 1 Duplicate", "kind": "task"}  # Duplicate ID
        ]
    }
    
    temp_file = create_temp_manifest(manifest)
    try:
        compiled = compile_journey(temp_file)
        print("  ✗ Should have failed but didn't")
        return False
    except CompilationError as e:
        if "duplicate" in str(e).lower() or "unique" in str(e).lower():
            print("  ✓ Correctly caught duplicate step IDs")
            return True
        else:
            print(f"  ✗ Wrong error: {e}")
            return False
    finally:
        temp_file.unlink()


def test_invalid_step_reference():
    """Test that invalid step references are caught."""
    print("Test: Invalid step reference")
    manifest = {
        "id": "test-002",
        "name": "Test Journey",
        "version": "1.0.0",
        "type": "linear",
        "steps": [
            {"id": "step1", "name": "Step 1", "kind": "task", "next": "nonexistent_step"}
        ]
    }
    
    temp_file = create_temp_manifest(manifest)
    try:
        compiled = compile_journey(temp_file)
        print("  ✗ Should have failed but didn't")
        return False
    except CompilationError as e:
        if "nonexistent" in str(e).lower() or "unknown" in str(e).lower():
            print("  ✓ Correctly caught invalid step reference")
            return True
        else:
            print(f"  ✗ Wrong error: {e}")
            return False
    finally:
        temp_file.unlink()


def test_missing_human_role():
    """Test that human steps without required fields are caught."""
    print("Test: Missing human step role")
    manifest = {
        "id": "test-003",
        "name": "Test Journey",
        "version": "1.0.0",
        "type": "hitl",
        "steps": [
            {
                "id": "approval",
                "name": "Approval Step",
                "kind": "human",
                "human": {
                    "approvalType": "manual-approval"
                    # Missing 'role' field
                }
            }
        ]
    }
    
    temp_file = create_temp_manifest(manifest)
    try:
        compiled = compile_journey(temp_file)
        print("  ✗ Should have failed but didn't")
        return False
    except CompilationError as e:
        if "role" in str(e).lower():
            print("  ✓ Correctly caught missing human step role")
            return True
        else:
            print(f"  ✗ Wrong error: {e}")
            return False
    finally:
        temp_file.unlink()


def test_invalid_loop_max_iterations():
    """Test that invalid loop maxIterations are caught."""
    print("Test: Invalid loop maxIterations")
    manifest = {
        "id": "test-004",
        "name": "Test Journey",
        "version": "1.0.0",
        "type": "looping",
        "steps": [
            {
                "id": "retry",
                "name": "Retry Step",
                "kind": "task",
                "loop": {
                    "mode": "while",
                    "condition": "retries < 3",
                    "maxIterations": 0  # Invalid: must be >= 1
                }
            }
        ]
    }
    
    temp_file = create_temp_manifest(manifest)
    try:
        compiled = compile_journey(temp_file)
        print("  ✗ Should have failed but didn't")
        return False
    except (CompilationError, Exception) as e:
        if "maxIterations" in str(e) or "minimum" in str(e).lower():
            print("  ✓ Correctly caught invalid maxIterations")
            return True
        else:
            print(f"  ✗ Wrong error: {e}")
            return False
    finally:
        temp_file.unlink()


def test_invalid_entry_step():
    """Test that invalid entry step reference is caught."""
    print("Test: Invalid entry step")
    manifest = {
        "id": "test-005",
        "name": "Test Journey",
        "version": "1.0.0",
        "type": "branching",
        "entry": "nonexistent_entry",
        "steps": [
            {"id": "step1", "name": "Step 1", "kind": "task"}
        ]
    }
    
    temp_file = create_temp_manifest(manifest)
    try:
        compiled = compile_journey(temp_file)
        print("  ✗ Should have failed but didn't")
        return False
    except CompilationError as e:
        if "entry" in str(e).lower() or "nonexistent" in str(e).lower():
            print("  ✓ Correctly caught invalid entry step")
            return True
        else:
            print(f"  ✗ Wrong error: {e}")
            return False
    finally:
        temp_file.unlink()


def run_all_negative_tests():
    """Run all negative test cases."""
    print("=" * 60)
    print("Negative Test Cases")
    print("=" * 60)
    print()
    
    tests = [
        test_duplicate_step_ids,
        test_invalid_step_reference,
        test_missing_human_role,
        test_invalid_loop_max_iterations,
        test_invalid_entry_step
    ]
    
    passed = 0
    failed = 0
    
    for test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"  ✗ Test raised exception: {e}")
            failed += 1
        print()
    
    print("=" * 60)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 60)
    
    return failed == 0


if __name__ == "__main__":
    success = run_all_negative_tests()
    sys.exit(0 if success else 1)
"""
Quick test runner for all compiler tests.
Run this after installing dependencies to verify everything works.
"""

import sys
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

def main():
    """Run all test scripts."""
    tests_dir = Path(__file__).parent / "tests"
    
    test_scripts = [
        "test_validation.py",
        "test_compilation.py",
        "test_negative_cases.py"
    ]
    
    print("=" * 60)
    print("Running All Compiler Tests")
    print("=" * 60)
    print()
    
    all_passed = True
    
    for test_script in test_scripts:
        test_path = tests_dir / test_script
        if not test_path.exists():
            print(f"⚠ Test script not found: {test_script}")
            continue
        
        print(f"Running: {test_script}")
        print("-" * 60)
        
        try:
            # Import and run the test module
            if test_script == "test_validation.py":
                from tests.test_validation import test_all_manifests
                success = test_all_manifests()
            elif test_script == "test_compilation.py":
                from tests.test_compilation import test_compile_all
                success = test_compile_all()
            elif test_script == "test_negative_cases.py":
                from tests.test_negative_cases import run_all_negative_tests
                success = run_all_negative_tests()
            else:
                success = False
            
            if not success:
                all_passed = False
            
        except Exception as e:
            print(f"✗ Error running {test_script}: {e}")
            import traceback
            traceback.print_exc()
            all_passed = False
        
        print()
    
    print("=" * 60)
    if all_passed:
        print("✓ All tests passed!")
    else:
        print("✗ Some tests failed")
    print("=" * 60)
    
    return all_passed


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
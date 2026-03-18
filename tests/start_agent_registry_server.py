"""
Start the Agent Registry API server on port 7000
"""
import uvicorn
import sys
from pathlib import Path

# Add src to path (parent directory's src folder)
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

# Add the reinvention_ai_integration_hub module directory for relative imports within that package
module_path = src_path / "reinvention_ai_integration_hub"
sys.path.insert(0, str(module_path))

if __name__ == "__main__":
    # Need to import after adding src to path
    from agent_registry_app import app
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=7000,
        log_level="info"
    )

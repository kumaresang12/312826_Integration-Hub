"""
Canvas - Real-time Journey Execution Client
Interactive client for executing journeys with live progress updates.
"""

import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Dict, Any, Optional

try:
    from fastmcp import Client as FastMCPClient
    from fastmcp.exceptions import ToolError
except Exception:  # pragma: no cover
    FastMCPClient = None  # type: ignore[assignment]
    ToolError = Exception  # type: ignore[assignment]

# Configuration
# Allow server URL to be overridden via environment variable (useful for Docker)
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8126/mcp")
# Allow inputs directory to be overridden via environment variable (useful for Docker)
INPUTS_DIR_ENV = os.getenv("INPUTS_DIR")
if INPUTS_DIR_ENV:
    INPUTS_DIR = Path(INPUTS_DIR_ENV)
else:
    BASE_DIR = Path(__file__).resolve().parent.parent
    INPUTS_DIR = BASE_DIR / "inputs"


def load_journey_manifest(filename: str) -> Dict[str, Any]:
    """Load a journey definition from a JSON file."""
    # Try as absolute path first, then relative to inputs folder
    path = Path(filename)
    if not path.is_absolute():
        path = INPUTS_DIR / filename
    
    if not path.exists():
        raise FileNotFoundError(f"Journey file not found: {path}")
    
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    
    # Unwrap if wrapped in "journey" key
    if isinstance(data, dict) and "journey" in data:
        return data["journey"]
    return data


async def call_mcp_tool(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Call an MCP tool using FastMCPClient and return the response."""
    if FastMCPClient is None:
        raise RuntimeError(
            "fastmcp is not installed. Install it with: pip install fastmcp"
        )
    
    async with FastMCPClient(MCP_SERVER_URL) as client:
        try:
            result = await client.call_tool(tool_name, arguments, timeout=30.0)
            
            # FastMCPClient returns a response object with data or structured_content
            # Check structured_content first (Pydantic models)
            if hasattr(result, 'structured_content') and result.structured_content is not None:
                content = result.structured_content
                if hasattr(content, 'model_dump'):
                    return content.model_dump()
                elif hasattr(content, 'dict'):
                    return content.dict()
                elif isinstance(content, dict):
                    return content
                else:
                    # It's a Pydantic model, try to convert
                    return dict(content) if hasattr(content, '__dict__') else {}
            
            # Fallback to data attribute
            if hasattr(result, 'data') and result.data is not None:
                if isinstance(result.data, dict):
                    return result.data
                elif hasattr(result.data, 'model_dump'):
                    return result.data.model_dump()
                elif hasattr(result.data, 'dict'):
                    return result.data.dict()
                else:
                    return {"data": result.data}
            
            # If neither exists, return empty dict
            print(f"[DEBUG] call_mcp_tool: No data found in result. Result type: {type(result)}, attributes: {dir(result)}")
            return {}
            
        except ToolError as e:
            print(f"[DEBUG] call_mcp_tool: ToolError - {e}")
            raise Exception(f"MCP tool error: {e}")
        except Exception as e:
            print(f"[DEBUG] call_mcp_tool: Exception - {type(e).__name__}: {e}")
            raise Exception(f"MCP error: {e}")


def extract_id_from_response(response: Dict[str, Any], key: str) -> Optional[str]:
    """Extract ID (journeyId/runId) from MCP response."""
    # FastMCPClient returns data directly, so check the dict directly
    if isinstance(response, dict):
        # Check if key exists directly
        if key in response:
            return response[key]
        # Check nested structures
        if "data" in response and isinstance(response["data"], dict):
            return response["data"].get(key)
        # Legacy format: check content array
        if "content" in response and isinstance(response["content"], list):
            content_text = response["content"][0].get("text", "").strip()
            if content_text.startswith("{"):
                data = json.loads(content_text)
                return data.get(key)
    return None


async def stream_journey_progress_from_tool(run_args: Dict[str, Any], journey_data: Dict[str, Any]):
    """
    Stream progress updates via MCP progress notifications using the FastMCP client.

    The server emits progress notifications via `Context.report_progress(...)`, which are delivered
    to the client through the MCP progress protocol (progressToken notifications).
    
    This implementation follows the pattern shown in context_demo/context_client.py:
    - Set progress_handler at client creation
    - Receive progress notifications via the handler
    - Update UI based on progress notifications only (no polling fallback)
    """
    if FastMCPClient is None:
        raise RuntimeError(
            "fastmcp is not installed for Canvas. Install it with: pip install -r canvas/requirements.txt"
        )

    # Shared state for progress handler
    progress_events_seen = 0
    progress_received = False
    
    async def on_progress(
        progress: float, 
        total: float | None, 
        message: str | None
    ) -> None:
        """
        Progress handler callback for receiving progress notifications from the server.
        
        This handler is called whenever the server emits a progress notification via
        ctx.report_progress(progress, total, message) in the journey.run tool.
        
        According to FastMCP client documentation (https://gofastmcp.com/clients/progress):
        - Progress handler receives three parameters: progress, total, and message
        - Handler should be set at client creation: Client(url, progress_handler=handler)
        - Progress notifications are sent as MCP protocol notifications
        
        Args:
            progress: Current progress value (e.g., 50.0)
            total: Expected total value for calculating percentage (e.g., 100.0), or None
            message: Optional status message from the server
        """
        nonlocal progress_events_seen, progress_received
        progress_events_seen += 1
        progress_received = True
        
        # Calculate percentage if total is provided
        if total is not None and total > 0:
            percentage = (progress / total) * 100.0
            status_msg = f"[{percentage:5.1f}%] {message or ''}"
        else:
            # If no total, just show progress value
            status_msg = f"[Progress: {progress}] {message or ''}"
        
        # Print progress updates when received from server
        print(f"[CLIENT] Received progress notification #{progress_events_seen}: {status_msg}")
        print(f"  {status_msg}")

    # Create client with progress_handler at initialization (as per FastMCP documentation)
    # This matches the pattern from context_demo/context_client.py
    print("\n" + "="*60)
    print("Journey Execution with Progress")
    print("="*60)
    print(f"Calling journey.run with args: {run_args}")
    print("Progress updates:")
    print(f"[CLIENT] Creating FastMCP client with progress_handler for {MCP_SERVER_URL}")
    
    async with FastMCPClient(MCP_SERVER_URL, progress_handler=on_progress) as client:
        print(f"[CLIENT] FastMCP client created. Client type: {type(client).__name__}")
        print(f"[CLIENT] About to call journey.run tool...")
        try:
            run_res = await client.call_tool(
                "journey.run",
                run_args,
                timeout=3600,
                raise_on_error=False,
            )
            
            if not progress_received:
                print("\n⚠ WARNING: No progress notifications were received!")
                print("  This suggests progress notifications may not be working with http transport.")
            else:
                print(f"\n✓ Journey execution completed!")
                if hasattr(run_res, 'data') and run_res.data:
                    print(f"  Result: {run_res.data}")
            
        except ToolError as e:
            print(f"\n✗ Tool error: {e}")
            if not progress_received:
                print("\n⚠ NOTE: No progress notifications were received before the error.")
                print("  This may indicate an issue with progress notification delivery.")
            raise
        except Exception as e:
            print(f"\n✗ Error: {type(e).__name__}: {e}")
            if "Timeout" in str(e) or "ReadTimeout" in str(e):
                print("\n" + "="*60)
                print("TIMEOUT ERROR EXPLANATION")
                print("="*60)
                print("The client timed out waiting for the server response.")
                print("\nWhat happened:")
                print("  1. Client called journey.run")
                print("  2. Server started executing and sending progress notifications")
                print("  3. Client waited for final response")
                print("  4. HTTP connection timed out (ReadTimeout)")
                print("\nRoot cause:")
                print("  With http transport, progress notifications are sent as")
                print("  separate MCP protocol messages. The client should receive them via")
                print("  progress_handler, but if they're not being delivered, the client")
                print("  waits indefinitely for the final HTTP response.")
                print("\nDiagnostics:")
                print(f"  Progress notifications received: {progress_received}")
                if not progress_received:
                    print("  → This confirms progress notifications aren't reaching the client.")
                    print("  → The server may be sending them, but http transport")
                    print("  → may not be delivering them properly to the client.")
            raise

        if getattr(run_res, "is_error", False):
            print("\n✗ Journey execution returned an error")
            error_content = getattr(run_res, 'content', None)
            # Try to extract error message
            if error_content and isinstance(error_content, list):
                for item in error_content:
                    if isinstance(item, dict) and 'text' in item:
                        print(f"  Error message: {item['text']}")
            return

        # Extract runId from the final tool response
        run_data = run_res.data or run_res.structured_content or {}
        run_id = None
        if isinstance(run_data, dict):
            run_id = run_data.get("runId")
        else:
            # It's a Pydantic model, access attribute directly
            run_id = getattr(run_data, "runId", None)

        # Display final status
        if run_id:
            try:
                status_res = await client.call_tool("journey.status", {"runId": run_id})
                status_raw = status_res.data or status_res.structured_content or {}
                # Convert Pydantic model to dict if needed
                if hasattr(status_raw, 'model_dump'):
                    status_data = status_raw.model_dump()
                elif hasattr(status_raw, 'dict'):
                    status_data = status_raw.dict()
                elif isinstance(status_raw, dict):
                    status_data = status_raw
                else:
                    status_data = {"status": getattr(status_raw, "status", "unknown")}

                status = status_data.get("status")
                if status == "completed":
                    print("\n✓ Journey completed successfully!")
                elif status == "failed":
                    error = status_data.get("error", "Unknown error")
                    print(f"\n✗ Journey failed: {error}")
            except Exception as e:
                print(f"\n⚠ Could not fetch final status: {e}")
                print("\n✓ Journey execution completed!")




async def execute_journey_from_file(filename: str, session_id: Optional[str] = None):
    """Execute a journey from a manifest file with real-time progress."""
    print("Canvas - Real-time Journey Execution Client\n")
    print(f"Loading journey from: {filename}\n")
    
    try:
        # Load journey
        journey_def = load_journey_manifest(filename)
        journey_name = journey_def.get("name", "Unnamed Journey")
        print(f"Journey: {journey_name}\n")
        
        # Compile journey
        print("Compiling journey...")
        try:
            compile_result = await call_mcp_tool("journey.compile", {"journey": journey_def})
            print(f"[DEBUG] Compile result type: {type(compile_result)}, content: {compile_result}")
            journey_id = extract_id_from_response(compile_result, "journeyId")
            
            if not journey_id:
                print("ERR Failed to compile journey")
                print(f"[DEBUG] Could not extract journeyId from response: {compile_result}")
                return
        except Exception as e:
            print(f"ERR Failed to compile journey: {e}")
            import traceback
            print(f"[DEBUG] Traceback: {traceback.format_exc()}")
            return
        
        print(f"OK Journey compiled (ID: {journey_id[:8]}...)\n")
        
        # Start journey execution (true MCP progress stream via FastMCP client)
        print("Starting journey execution with MCP progress stream...")
        run_args = {"journeyId": journey_id}
        if session_id:
            run_args["sessionId"] = session_id

        await stream_journey_progress_from_tool(run_args, journey_def)
        
    except FileNotFoundError as e:
        print(f"ERR {e}")
    except Exception as e:
        print(f"ERR Error: {e!r}")


async def main():
    """Direct implementation - execute a journey from a file."""
    # Get journey file from command-line arguments
    if len(sys.argv) < 2:
        print("Usage: python canvas.py <journey_file>")
        print("Example: python canvas.py example_journey_correct.json")
        sys.exit(1)
    
    journey_file = sys.argv[1]
    
    # Check server connection using FastMCPClient (matching context_client.py pattern)
    try:
        async with FastMCPClient(MCP_SERVER_URL) as test_client:
            # Try to list tools to verify connection
            tools = await test_client.list_tools()
            print(f"Connected to server! Found {len(tools)} tools.")
    except Exception as e:
        print(f"ERR Cannot connect to MCP server at {MCP_SERVER_URL}")
        print(f"Make sure the server is running: python mcp-server/server.py")
        print(f"Or if using Docker: docker-compose up")
        print(f"Error: {e}")
        sys.exit(1)
    
    # Execute the journey file
    await execute_journey_from_file(journey_file)


if __name__ == "__main__":
    asyncio.run(main())

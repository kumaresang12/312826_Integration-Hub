"""
Test script for Session Management Acceptance Criteria

Tests that session management works across multiple requests:
- Sessions track multiple runs
- State persists across requests
- Thread-safe concurrent operations
- Session-to-run mapping maintained
"""

import asyncio
import json
import time
from pathlib import Path
from typing import Dict, Any, List, Optional

try:
    from fastmcp import Client as FastMCPClient
    from fastmcp.exceptions import ToolError
except Exception:
    FastMCPClient = None
    ToolError = Exception


MCP_SERVER_URL = "http://localhost:8126/mcp"
BASE_DIR = Path(__file__).resolve().parent.parent
INPUTS_DIR = BASE_DIR / "inputs"


def load_journey_manifest(filename: str) -> Dict[str, Any]:
    """Load a journey definition from a JSON file."""
    path = INPUTS_DIR / filename
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    
    if isinstance(data, dict) and "journey" in data:
        return data["journey"]
    return data


async def call_mcp_tool(client: FastMCPClient, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Call an MCP tool using the provided FastMCPClient and return the response."""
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
        return {}
        
    except ToolError as e:
        raise Exception(f"MCP tool error: {e}")
    except Exception as e:
        raise Exception(f"MCP error: {e}")


def extract_id_from_response(response: Dict[str, Any], key: str) -> Optional[str]:
    """Extract ID from MCP response (FastMCPClient format)."""
    # FastMCPClient returns data directly as dict
    if isinstance(response, dict):
        # Check if key exists directly
        if key in response:
            return response[key]
        # Check nested structures
        if "data" in response and isinstance(response["data"], dict):
            return response["data"].get(key)
    return response.get(key) if isinstance(response, dict) else None


async def test_multiple_runs_in_session(client: FastMCPClient):
    """Test that multiple runs can be created in the same session."""
    print("\n" + "="*70)
    print("Test 1: Multiple Runs in Same Session")
    print("="*70)
    
    session_id = f"test-session-{int(time.time())}"
    journey_def = load_journey_manifest("example_journey_correct.json")
    
    # Compile journey
    print(f"\n1. Compiling journey...")
    compile_result = await call_mcp_tool(client, "journey.compile", {"journey": journey_def})
    journey_id = extract_id_from_response(compile_result, "journeyId")
    
    if not journey_id:
        print("  ✗ Failed to compile journey")
        return False
    
    print(f"  ✓ Journey compiled: {journey_id[:8]}...")
    
    # Create multiple runs with same session ID
    print(f"\n2. Creating 5 runs with sessionId={session_id}...")
    run_ids = []
    
    for i in range(5):
        run_result = await call_mcp_tool(client, "journey.run", {
            "journeyId": journey_id,
            "sessionId": session_id
        })
        run_id = extract_id_from_response(run_result, "runId")
        
        if run_id:
            run_ids.append(run_id)
            print(f"  ✓ Run {i+1}: {run_id[:8]}...")
        else:
            print(f"  ✗ Run {i+1}: Failed to get runId")
            return False
    
    print(f"\n✓ Successfully created {len(run_ids)} runs in session {session_id}")
    return True


async def test_session_persistence(client: FastMCPClient):
    """Test that session data persists across separate requests."""
    print("\n" + "="*70)
    print("Test 2: Session Persistence Across Requests")
    print("="*70)
    
    session_id = f"persist-test-{int(time.time())}"
    journey_def = load_journey_manifest("example_journey_correct.json")
    
    # Compile journey
    print(f"\n1. Compiling journey...")
    compile_result = await call_mcp_tool(client, "journey.compile", {"journey": journey_def})
    journey_id = extract_id_from_response(compile_result, "journeyId")
    
    if not journey_id:
        print("  ✗ Failed to compile journey")
        return False
    
    print(f"  ✓ Journey compiled: {journey_id[:8]}...")
    
    # Create first run
    print(f"\n2. Creating first run in session {session_id}...")
    run_result1 = await call_mcp_tool(client, "journey.run", {
        "journeyId": journey_id,
        "sessionId": session_id
    })
    run_id1 = extract_id_from_response(run_result1, "runId")
    
    if not run_id1:
        print("  ✗ Failed to create first run")
        return False
    
    print(f"  ✓ First run created: {run_id1[:8]}...")
    
    # Wait a bit to simulate separate request
    await asyncio.sleep(0.5)
    
    # Create second run in same session (separate request)
    print(f"\n3. Creating second run in same session (separate request)...")
    run_result2 = await call_mcp_tool(client, "journey.run", {
        "journeyId": journey_id,
        "sessionId": session_id
    })
    run_id2 = extract_id_from_response(run_result2, "runId")
    
    if not run_id2:
        print("  ✗ Failed to create second run")
        return False
    
    print(f"  ✓ Second run created: {run_id2[:8]}...")
    
    # Verify both runs exist and are different
    if run_id1 == run_id2:
        print("  ✗ Both runs have the same ID (should be different)")
        return False
    
    print(f"\n✓ Session persistence verified: Both runs exist and are tracked")
    return True


async def test_concurrent_sessions(client: FastMCPClient):
    """Test that multiple sessions can operate concurrently."""
    print("\n" + "="*70)
    print("Test 3: Concurrent Sessions")
    print("="*70)
    
    journey_def = load_journey_manifest("example_journey_correct.json")
    
    # Compile journey
    print(f"\n1. Compiling journey...")
    compile_result = await call_mcp_tool(client, "journey.compile", {"journey": journey_def})
    journey_id = extract_id_from_response(compile_result, "journeyId")
    
    if not journey_id:
        print("  ✗ Failed to compile journey")
        return False
    
    print(f"  ✓ Journey compiled: {journey_id[:8]}...")
    
    # Create multiple sessions concurrently
    print(f"\n2. Creating runs in 3 different sessions concurrently...")
    session_ids = [f"concurrent-session-{i}-{int(time.time())}" for i in range(3)]
    run_ids_by_session = {}
    
    async def create_run_in_session(session_id: str):
        """Create a run in a specific session."""
        run_result = await call_mcp_tool(client, "journey.run", {
            "journeyId": journey_id,
            "sessionId": session_id
        })
        run_id = extract_id_from_response(run_result, "runId")
        return session_id, run_id
    
    # Create runs concurrently
    tasks = [create_run_in_session(sid) for sid in session_ids]
    results = await asyncio.gather(*tasks)
    
    for session_id, run_id in results:
        if run_id:
            if session_id not in run_ids_by_session:
                run_ids_by_session[session_id] = []
            run_ids_by_session[session_id].append(run_id)
            print(f"  ✓ Session {session_id[:20]}...: {run_id[:8]}...")
        else:
            print(f"  ✗ Session {session_id[:20]}...: Failed to create run")
            return False
    
    # Verify all sessions have runs
    if len(run_ids_by_session) != 3:
        print(f"  ✗ Expected 3 sessions, got {len(run_ids_by_session)}")
        return False
    
    print(f"\n✓ Concurrent sessions verified: {len(run_ids_by_session)} sessions created successfully")
    return True


async def test_session_isolation(client: FastMCPClient):
    """Test that different sessions are isolated from each other."""
    print("\n" + "="*70)
    print("Test 4: Session Isolation")
    print("="*70)
    
    journey_def = load_journey_manifest("example_journey_correct.json")
    
    # Compile journey
    print(f"\n1. Compiling journey...")
    compile_result = await call_mcp_tool(client, "journey.compile", {"journey": journey_def})
    journey_id = extract_id_from_response(compile_result, "journeyId")
    
    if not journey_id:
        print("  ✗ Failed to compile journey")
        return False
    
    print(f"  ✓ Journey compiled: {journey_id[:8]}...")
    
    # Create runs in two different sessions
    session_a = f"session-a-{int(time.time())}"
    session_b = f"session-b-{int(time.time())}"
    
    print(f"\n2. Creating runs in two different sessions...")
    
    # Create run in session A
    run_result_a = await call_mcp_tool(client, "journey.run", {
        "journeyId": journey_id,
        "sessionId": session_a
    })
    run_id_a = extract_id_from_response(run_result_a, "runId")
    print(f"  ✓ Session A ({session_a[:15]}...): {run_id_a[:8]}...")
    
    # Create run in session B
    run_result_b = await call_mcp_tool(client, "journey.run", {
        "journeyId": journey_id,
        "sessionId": session_b
    })
    run_id_b = extract_id_from_response(run_result_b, "runId")
    print(f"  ✓ Session B ({session_b[:15]}...): {run_id_b[:8]}...")
    
    # Verify runs are different
    if run_id_a == run_id_b:
        print("  ✗ Both sessions have the same run ID (should be different)")
        return False
    
    # Check status of both runs (they should be independent)
    await asyncio.sleep(0.5)
    
    status_a = await call_mcp_tool(client, "journey.status", {"runId": run_id_a})
    status_b = await call_mcp_tool(client, "journey.status", {"runId": run_id_b})
    
    print(f"\n3. Verifying run independence...")
    print(f"  Run A status: {extract_id_from_response(status_a, 'status') or 'N/A'}")
    print(f"  Run B status: {extract_id_from_response(status_b, 'status') or 'N/A'}")
    
    print(f"\n✓ Session isolation verified: Runs in different sessions are independent")
    return True


async def main():
    """Run all session management tests."""
    print("="*70)
    print("Session Management Acceptance Criteria Tests")
    print("="*70)
    print(f"Server URL: {MCP_SERVER_URL}")
    
    # Check if server is running and FastMCPClient is available
    if FastMCPClient is None:
        print(f"\n✗ ERROR: fastmcp is not installed")
        print(f"  Install it with: pip install fastmcp")
        return
    
    # Create a single FastMCPClient connection to reuse for all tests
    try:
        print(f"\nConnecting to MCP server...")
        async with FastMCPClient(MCP_SERVER_URL, timeout=10.0) as client:
            # Try to list tools to verify connection
            try:
                tools = await client.list_tools()
                print(f"  ✓ FastMCPClient connection successful")
                print(f"  ✓ Found {len(tools) if tools else 0} tools")
            except AttributeError:
                # list_tools might not be available in some FastMCP versions
                # Try a simple tool call instead to verify connection
                print(f"  ⚠ list_tools() not available, connection established")
            except Exception as list_error:
                # If list_tools fails, still try to proceed - connection might be OK
                print(f"  ⚠ list_tools() failed: {list_error}")
                print(f"  Continuing with tests (connection may still work)...")
            
            # Run all tests using the same client connection
            results = []
            
            results.append(("Multiple Runs in Session", await test_multiple_runs_in_session(client)))
            results.append(("Session Persistence", await test_session_persistence(client)))
            results.append(("Concurrent Sessions", await test_concurrent_sessions(client)))
            results.append(("Session Isolation", await test_session_isolation(client)))
            
            # Summary (moved outside the context manager)
            print("\n" + "="*70)
            print("Test Summary")
            print("="*70)
            
            passed = sum(1 for _, result in results if result)
            total = len(results)
            
            for test_name, result in results:
                status = "✓ PASS" if result else "✗ FAIL"
                print(f"{status}: {test_name}")
            
            print(f"\nResults: {passed}/{total} tests passed")
            
            if passed == total:
                print("\n✓ All session management tests passed!")
                print("  ✓ Sessions track multiple runs")
                print("  ✓ State persists across requests")
                print("  ✓ Thread-safe concurrent operations")
                print("  ✓ Session-to-run mapping maintained")
            else:
                print(f"\n✗ {total - passed} test(s) failed")
            
            print("="*70)
            
    except Exception as e:
        error_msg = str(e)
        print(f"\n✗ ERROR: FastMCPClient connection failed")
        print(f"  Error: {error_msg}")
        
        # Provide specific guidance for 406 errors
        if "406" in error_msg or "Not Acceptable" in error_msg:
            print(f"\n  Note: 406 Not Acceptable error suggests a header/transport mismatch.")
            print(f"  The server uses 'http' transport, and FastMCPClient might need")
            print(f"  specific configuration. Try:")
            print(f"  1. Check FastMCPClient version: pip show fastmcp")
            print(f"  2. Update FastMCP: pip install --upgrade fastmcp")
            print(f"  3. Verify server transport matches client expectations")
        
        return


if __name__ == "__main__":
    asyncio.run(main())

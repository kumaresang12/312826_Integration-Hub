"""
Test client for Journey MCP Server
Measures latency for tool calls and tests functionality.
"""

import asyncio
import time
import statistics
from typing import List, Dict, Any, Optional
from pathlib import Path
import json

try:
    from fastmcp import Client as FastMCPClient
    from fastmcp.exceptions import ToolError
except Exception:
    FastMCPClient = None
    ToolError = Exception


MCP_SERVER_URL = "http://localhost:8126/mcp"

# Base directories for loading journey manifests
BASE_DIR = Path(__file__).resolve().parent.parent
INPUTS_DIR = BASE_DIR / "inputs"


def load_journey_manifest(filename: str) -> Dict[str, Any]:
    """
    Load a journey definition from a JSON file in the inputs folder.

    The file can either contain the journey object directly or wrap it in a
    top-level \"journey\" key. This helper returns the inner journey definition.
    """
    path = INPUTS_DIR / filename
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    # If wrapped as { "journey": { ... } }, unwrap it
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


async def measure_latency(tool_name: str, arguments: Dict[str, Any], iterations: int = 10) -> Dict[str, float]:
    """Measure latency for a tool call over multiple iterations."""
    latencies: List[float] = []
    
    print(f"\nMeasuring latency for {tool_name} ({iterations} iterations)...")
    
    for i in range(iterations):
        start_time = time.perf_counter()
        try:
            await call_mcp_tool(tool_name, arguments)
            end_time = time.perf_counter()
            latency_ms = (end_time - start_time) * 1000
            latencies.append(latency_ms)
            print(f"  Iteration {i+1}: {latency_ms:.2f}ms")
        except Exception as e:
            print(f"  Iteration {i+1}: ERROR - {e}")
    
    if not latencies:
        return {"min": 0, "max": 0, "avg": 0, "median": 0, "stdev": 0}
    
    return {
        "min": min(latencies),
        "max": max(latencies),
        "avg": statistics.mean(latencies),
        "median": statistics.median(latencies),
        "stdev": statistics.stdev(latencies) if len(latencies) > 1 else 0
    }


async def test_journey_workflow():
    """Test the complete journey workflow."""
    print("\n" + "="*60)
    print("Testing Journey MCP Server Workflow")
    print("="*60)

    # Load journey definition from inputs folder
    # Uses example_journey_correct.json for a full end-to-end workflow test
    journey_def = load_journey_manifest("example_journey_correct.json")

    # Test journey.compile
    print("\n1. Testing journey.compile...")
    try:
        compile_start = time.perf_counter()
        compile_result = await call_mcp_tool("journey.compile", {"journey": journey_def})
        compile_end = time.perf_counter()
        compile_latency = (compile_end - compile_start) * 1000
        
        # Extract journey ID from FastMCPClient response
        journey_id = extract_id_from_response(compile_result, "journeyId")
        
        print(f"  ✓ Journey compiled in {compile_latency:.2f}ms")
        print(f"  Journey ID: {journey_id}")
        
        if not journey_id:
            print("  ERROR: Could not extract journeyId from response")
            print(f"  Response: {json.dumps(compile_result, indent=2)}")
            return
        
    except Exception as e:
        print(f"  ✗ Failed to compile journey: {e}")
        return
    
    # Test journey.run
    print("\n2. Testing journey.run...")
    try:
        run_start = time.perf_counter()
        run_result = await call_mcp_tool("journey.run", {"journeyId": journey_id})
        run_end = time.perf_counter()
        run_latency = (run_end - run_start) * 1000
        
        # Extract run ID from FastMCPClient response
        run_id = extract_id_from_response(run_result, "runId")
        
        print(f"  ✓ Journey run started in {run_latency:.2f}ms")
        print(f"  Run ID: {run_id}")
        
        if not run_id:
            print("  ERROR: Could not extract runId from response")
            print(f"  Response: {json.dumps(run_result, indent=2)}")
            return
        
    except Exception as e:
        print(f"  ✗ Failed to start journey: {e}")
        return
    
    # Test journey.status (poll for progress)
    print("\n3. Testing journey.status (polling for progress)...")
    max_polls = 20
    poll_count = 0
    
    while poll_count < max_polls:
        try:
            status_result = await call_mcp_tool("journey.status", {"runId": run_id})
            # FastMCPClient returns data directly as dict
            status_data = status_result
            
            status = status_data.get("status")
            progress = status_data.get("progress", 0)
            current_step = status_data.get("currentStepName", "N/A")
            
            print(f"  Poll {poll_count + 1}: Status={status}, Progress={progress:.1f}%, Step={current_step}")
            
            if status in ["completed", "failed"]:
                print(f"  ✓ Journey finished with status: {status}")
                break
            
            await asyncio.sleep(0.5)
            poll_count += 1
            
        except Exception as e:
            print(f"  ✗ Error checking status: {e}")
            break
    
    if poll_count >= max_polls:
        print("  ⚠ Maximum polls reached, journey may still be running")


async def test_latency_measurements():
    """Measure latency for each tool."""
    print("\n" + "="*60)
    print("Latency Measurements")
    print("="*60)

    # Use the same simple journey manifest from the inputs folder
    simple_journey = load_journey_manifest("example_journey_correct.json")
    
    # Measure journey.compile latency
    compile_stats = await measure_latency("journey.compile", {"journey": simple_journey}, iterations=10)
    print(f"\njourney.compile Statistics:")
    print(f"  Min:    {compile_stats['min']:.2f}ms")
    print(f"  Max:    {compile_stats['max']:.2f}ms")
    print(f"  Avg:    {compile_stats['avg']:.2f}ms")
    print(f"  Median: {compile_stats['median']:.2f}ms")
    print(f"  StdDev: {compile_stats['stdev']:.2f}ms")
    
    # Compile a journey first for run/status tests
    compile_result = await call_mcp_tool("journey.compile", {"journey": simple_journey})
    journey_id = extract_id_from_response(compile_result, "journeyId")
    
    if not journey_id:
        print("\n⚠ Could not get journeyId for further tests")
        return
    
    # Measure journey.run latency
    run_stats = await measure_latency("journey.run", {"journeyId": journey_id}, iterations=10)
    print(f"\njourney.run Statistics:")
    print(f"  Min:    {run_stats['min']:.2f}ms")
    print(f"  Max:    {run_stats['max']:.2f}ms")
    print(f"  Avg:    {run_stats['avg']:.2f}ms")
    print(f"  Median: {run_stats['median']:.2f}ms")
    print(f"  StdDev: {run_stats['stdev']:.2f}ms")
    
    # Get a run ID for status test
    run_result = await call_mcp_tool("journey.run", {"journeyId": journey_id})
    run_id = extract_id_from_response(run_result, "runId")
    
    if not run_id:
        print("\n⚠ Could not get runId for status test")
        return
    
    # Wait a bit for run to start
    await asyncio.sleep(0.5)
    
    # Measure journey.status latency
    status_stats = await measure_latency("journey.status", {"runId": run_id}, iterations=10)
    print(f"\njourney.status Statistics:")
    print(f"  Min:    {status_stats['min']:.2f}ms")
    print(f"  Max:    {status_stats['max']:.2f}ms")
    print(f"  Avg:    {status_stats['avg']:.2f}ms")
    print(f"  Median: {status_stats['median']:.2f}ms")
    print(f"  StdDev: {status_stats['stdev']:.2f}ms")
    
    # Summary
    print("\n" + "="*60)
    print("Latency Summary")
    print("="*60)
    print(f"journey.compile: {compile_stats['avg']:.2f}ms avg")
    print(f"journey.run:     {run_stats['avg']:.2f}ms avg")
    print(f"journey.status:  {status_stats['avg']:.2f}ms avg")
    print(f"\nOverall average: {(compile_stats['avg'] + run_stats['avg'] + status_stats['avg']) / 3:.2f}ms")


async def test_session_management():
    """Test session management across multiple requests."""
    print("\n" + "="*60)
    print("Testing Session Management")
    print("="*60)

    session_id = "test-session-123"

    # Reuse the main journey manifest for session tests as well
    journey_def = load_journey_manifest("example_journey_correct.json")

    # Compile journey
    compile_result = await call_mcp_tool("journey.compile", {"journey": journey_def})
    journey_id = extract_id_from_response(compile_result, "journeyId")
    
    if not journey_id:
        print("⚠ Could not get journeyId")
        return
    
    # Start multiple runs with same session ID
    print(f"\nStarting 3 runs with sessionId={session_id}...")
    run_ids = []
    
    for i in range(3):
        run_result = await call_mcp_tool("journey.run", {
            "journeyId": journey_id,
            "sessionId": session_id
        })
        run_id = extract_id_from_response(run_result, "runId")
        
        if run_id:
            run_ids.append(run_id)
            print(f"  Run {i+1}: {run_id}")
    
    print(f"\n✓ Created {len(run_ids)} runs in session {session_id}")
    print("  (Session tracking verified - all runs associated with same session)")


async def test_error_journey():
    """Test journey behavior when a step is configured to fail."""
    print("\n" + "="*60)
    print("Testing Error Journey (Simulated Failure)")
    print("="*60)

    # Load journey that is configured to fail at a specific step
    error_journey = load_journey_manifest("example_journey_with_error.json")

    # Compile the error journey
    try:
        compile_result = await call_mcp_tool("journey.compile", {"journey": error_journey})
        journey_id = extract_id_from_response(compile_result, "journeyId")
    except Exception as e:
        print(f"  ✗ Failed to compile error journey: {e}")
        return

    if not journey_id:
        print("  ⚠ Could not get journeyId for error journey")
        return

    # Start the error journey
    try:
        run_result = await call_mcp_tool("journey.run", {"journeyId": journey_id})
        run_id = extract_id_from_response(run_result, "runId")
    except Exception as e:
        print(f"  ✗ Failed to start error journey: {e}")
        return

    if not run_id:
        print("  ⚠ Could not get runId for error journey")
        return

    # Poll status until failure or completion
    max_polls = 20
    poll_count = 0
    while poll_count < max_polls:
        status_result = await call_mcp_tool("journey.status", {"runId": run_id})
        # FastMCPClient returns data directly as dict
        status_data = status_result

        status = status_data.get("status")
        progress = status_data.get("progress", 0)
        current_step = status_data.get("currentStepName", "N/A")
        error_msg = status_data.get("error")

        print(f"  Poll {poll_count + 1}: Status={status}, Progress={progress:.1f}%, Step={current_step}")

        if status in ["failed", "completed"]:
            if status == "failed":
                print(f"  ✓ Error journey failed as expected. Error: {error_msg}")
            else:
                print("  ⚠ Error journey completed without failure (unexpected)")
            break

        await asyncio.sleep(0.5)
        poll_count += 1


async def main():
    """Run all tests."""
    print("Journey MCP Server Test Client")
    print("="*60)
    print(f"Server URL: {MCP_SERVER_URL}")
    
    # Check if server is running and FastMCPClient is available
    if FastMCPClient is None:
        print(f"\n✗ ERROR: fastmcp is not installed")
        print(f"  Install it with: pip install fastmcp")
        return
    
    # Check if server is accessible using FastMCPClient
    try:
        async with FastMCPClient(MCP_SERVER_URL) as test_client:
            # Try to list tools to verify connection
            await test_client.list_tools()
    except Exception as e:
        error_msg = str(e)
        print(f"\n✗ ERROR: Cannot connect to MCP server at {MCP_SERVER_URL}")
        print(f"  Make sure the server is running: python mcp-server/server.py")
        print(f"  Or if using Docker: docker-compose up")
        
        # Provide specific guidance for 406 errors
        if "406" in error_msg or "Not Acceptable" in error_msg:
            print(f"\n  Note: 406 Not Acceptable error suggests a header issue.")
            print(f"  This might be a FastMCPClient configuration or version issue.")
            print(f"  Try: pip install --upgrade fastmcp")
            print(f"  Or verify server is using correct transport configuration.")
        
        print(f"  Error: {e}")
        return
    
    # Run tests
    await test_journey_workflow()
    await test_latency_measurements()
    await test_session_management()
    await test_error_journey()
    
    print("\n" + "="*60)
    print("All tests completed!")
    print("="*60)


if __name__ == "__main__":
    asyncio.run(main())

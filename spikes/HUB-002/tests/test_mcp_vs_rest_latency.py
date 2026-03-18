"""
Test script for MCP vs REST API Latency Comparison

Compares latency between:
- MCP protocol (via FastMCPClient) on port 8126
- REST API (via direct HTTP) on port 8127

Tests all three operations:
- journey.compile
- journey.run
- journey.status
"""

import asyncio
import time
import statistics
from typing import List, Dict, Any, Optional
from pathlib import Path
import httpx
import json

try:
    from fastmcp import Client as FastMCPClient
    from fastmcp.exceptions import ToolError
except Exception:
    FastMCPClient = None
    ToolError = Exception


MCP_SERVER_URL = "http://localhost:8126/mcp"
REST_API_URL = "http://localhost:8127"
BASE_DIR = Path(__file__).resolve().parent.parent
INPUTS_DIR = BASE_DIR / "inputs"

# Test configuration
ITERATIONS = 5  # Number of iterations for each test


def load_journey_manifest(filename: str) -> Dict[str, Any]:
    """Load a journey definition from a JSON file."""
    path = INPUTS_DIR / filename
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    
    if isinstance(data, dict) and "journey" in data:
        return data["journey"]
    return data


def extract_id_from_response(response: Dict[str, Any], key: str) -> Optional[str]:
    """Extract ID from response (works for both MCP and REST)."""
    if isinstance(response, dict):
        if key in response:
            return response[key]
        if "data" in response and isinstance(response["data"], dict):
            return response["data"].get(key)
    return response.get(key) if isinstance(response, dict) else None


def calculate_expected_execution_time(journey_def: Dict[str, Any]) -> float:
    """
    Calculate expected execution time from journey definition.
    Sums up all step delays (default 1.0s per step if not specified).
    Returns time in milliseconds.
    """
    total_time_sec = 0.0
    steps = journey_def.get("steps", [])
    
    for step in steps:
        step_delay = 1.0  # Default delay per step
        if step.get("config") and "delay" in step.get("config", {}):
            step_delay = float(step["config"]["delay"])
        total_time_sec += step_delay
    
    return total_time_sec * 1000  # Convert to milliseconds


# ============================================================================
# MCP Client Functions
# ============================================================================

async def call_mcp_tool(client: FastMCPClient, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Call an MCP tool using FastMCPClient and return the response."""
    try:
        result = await client.call_tool(tool_name, arguments, timeout=30.0)
        
        # FastMCPClient returns a response object with data or structured_content
        if hasattr(result, 'structured_content') and result.structured_content is not None:
            content = result.structured_content
            if hasattr(content, 'model_dump'):
                return content.model_dump()
            elif hasattr(content, 'dict'):
                return content.dict()
            elif isinstance(content, dict):
                return content
            else:
                return dict(content) if hasattr(content, '__dict__') else {}
        
        if hasattr(result, 'data') and result.data is not None:
            if isinstance(result.data, dict):
                return result.data
            elif hasattr(result.data, 'model_dump'):
                return result.data.model_dump()
            elif hasattr(result.data, 'dict'):
                return result.data.dict()
            else:
                return {"data": result.data}
        
        return {}
        
    except ToolError as e:
        raise Exception(f"MCP tool error: {e}")
    except Exception as e:
        raise Exception(f"MCP error: {e}")


async def measure_mcp_latency(
    client: FastMCPClient,
    tool_name: str,
    arguments: Dict[str, Any],
    iterations: int = ITERATIONS
) -> Dict[str, float]:
    """Measure MCP tool call latency."""
    latencies: List[float] = []
    
    for i in range(iterations):
        start_time = time.perf_counter()
        try:
            await call_mcp_tool(client, tool_name, arguments)
            end_time = time.perf_counter()
            latency_ms = (end_time - start_time) * 1000
            latencies.append(latency_ms)
        except Exception as e:
            if i == 0:  # Only show first error
                print(f"  ✗ MCP error: {e}")
    
    if not latencies:
        return {"min": 0, "max": 0, "avg": 0, "median": 0, "stdev": 0, "p95": 0, "p99": 0}
    
    sorted_latencies = sorted(latencies)
    p95_idx = int(len(sorted_latencies) * 0.95)
    p99_idx = int(len(sorted_latencies) * 0.99)
    
    return {
        "min": min(latencies),
        "max": max(latencies),
        "avg": statistics.mean(latencies),
        "median": statistics.median(latencies),
        "stdev": statistics.stdev(latencies) if len(latencies) > 1 else 0,
        "p95": sorted_latencies[p95_idx] if p95_idx < len(sorted_latencies) else sorted_latencies[-1],
        "p99": sorted_latencies[p99_idx] if p99_idx < len(sorted_latencies) else sorted_latencies[-1]
    }


# ============================================================================
# REST API Client Functions
# ============================================================================

async def call_rest_api(
    client: httpx.AsyncClient,
    endpoint: str,
    method: str = "POST",
    json_data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Call REST API endpoint and return the response."""
    url = f"{REST_API_URL}{endpoint}"
    
    if method == "POST":
        response = await client.post(url, json=json_data or {})
    elif method == "GET":
        response = await client.get(url)
    else:
        raise ValueError(f"Unsupported method: {method}")
    
    response.raise_for_status()
    return response.json()


async def measure_rest_latency(
    client: httpx.AsyncClient,
    endpoint: str,
    method: str = "POST",
    json_data: Optional[Dict[str, Any]] = None,
    iterations: int = ITERATIONS
) -> Dict[str, float]:
    """Measure REST API call latency."""
    latencies: List[float] = []
    
    for i in range(iterations):
        start_time = time.perf_counter()
        try:
            await call_rest_api(client, endpoint, method, json_data)
            end_time = time.perf_counter()
            latency_ms = (end_time - start_time) * 1000
            latencies.append(latency_ms)
        except Exception as e:
            if i == 0:  # Only show first error
                print(f"  ✗ REST error: {e}")
    
    if not latencies:
        return {"min": 0, "max": 0, "avg": 0, "median": 0, "stdev": 0, "p95": 0, "p99": 0}
    
    sorted_latencies = sorted(latencies)
    p95_idx = int(len(sorted_latencies) * 0.95)
    p99_idx = int(len(sorted_latencies) * 0.99)
    
    return {
        "min": min(latencies),
        "max": max(latencies),
        "avg": statistics.mean(latencies),
        "median": statistics.median(latencies),
        "stdev": statistics.stdev(latencies) if len(latencies) > 1 else 0,
        "p95": sorted_latencies[p95_idx] if p95_idx < len(sorted_latencies) else sorted_latencies[-1],
        "p99": sorted_latencies[p99_idx] if p99_idx < len(sorted_latencies) else sorted_latencies[-1]
    }


async def measure_rest_run_latency(
    client: httpx.AsyncClient,
    journey_id: str,
    iterations: int = ITERATIONS
) -> Dict[str, float]:
    """
    Measure REST API journey.run latency including execution time.
    Since REST API returns immediately and runs in background, we need to:
    1. Call /api/journey/run to start execution
    2. Poll /api/journey/status/{runId} until status is 'completed' or 'failed'
    3. Measure total time from start of run call until completion
    """
    latencies: List[float] = []
    
    for i in range(iterations):
        start_time = time.perf_counter()
        try:
            # Start the journey run
            run_response = await call_rest_api(
                client,
                "/api/journey/run",
                method="POST",
                json_data={"journeyId": journey_id}
            )
            run_id = extract_id_from_response(run_response, "runId")
            
            if not run_id:
                if i == 0:  # Only show first error
                    print(f"  ✗ REST error: No runId in response")
                continue
            
            # Poll status until completion
            max_polls = 1000  # Safety limit
            poll_count = 0
            poll_interval = 0.1  # 100ms between polls
            
            while poll_count < max_polls:
                status_response = await call_rest_api(
                    client,
                    f"/api/journey/status/{run_id}",
                    method="GET"
                )
                
                status = status_response.get("status", "").lower()
                if status in ("completed", "failed"):
                    # Journey finished
                    end_time = time.perf_counter()
                    latency_ms = (end_time - start_time) * 1000
                    latencies.append(latency_ms)
                    break
                
                # Wait before next poll
                await asyncio.sleep(poll_interval)
                poll_count += 1
            
            if poll_count >= max_polls:
                if i == 0:  # Only show first error
                    print(f"  ✗ REST error: Timeout waiting for completion")
                
        except Exception as e:
            if i == 0:  # Only show first error
                print(f"  ✗ REST error: {e}")
    
    if not latencies:
        return {"min": 0, "max": 0, "avg": 0, "median": 0, "stdev": 0, "p95": 0, "p99": 0}
    
    sorted_latencies = sorted(latencies)
    p95_idx = int(len(sorted_latencies) * 0.95)
    p99_idx = int(len(sorted_latencies) * 0.99)
    
    return {
        "min": min(latencies),
        "max": max(latencies),
        "avg": statistics.mean(latencies),
        "median": statistics.median(latencies),
        "stdev": statistics.stdev(latencies) if len(latencies) > 1 else 0,
        "p95": sorted_latencies[p95_idx] if p95_idx < len(sorted_latencies) else sorted_latencies[-1],
        "p99": sorted_latencies[p99_idx] if p99_idx < len(sorted_latencies) else sorted_latencies[-1]
    }


# ============================================================================
# Comparison Tests
# ============================================================================

async def compare_compile_latency():
    """Compare journey.compile latency between MCP and REST."""
    print("\n" + "="*80)
    print("journey.compile")
    print("="*80)
    
    journey_def = load_journey_manifest("example_journey_correct.json")
    mcp_stats = {}
    rest_stats = {}
    
    # Test MCP
    if FastMCPClient is None:
        print("⚠ MCP Client not available")
    else:
        try:
            async with FastMCPClient(MCP_SERVER_URL) as mcp_client:
                mcp_stats = await measure_mcp_latency(
                    mcp_client,
                    "journey.compile",
                    {"journey": journey_def},
                    iterations=ITERATIONS
                )
        except Exception as e:
            print(f"✗ MCP test failed: {e}")
    
    # Test REST
    try:
        async with httpx.AsyncClient(timeout=30.0) as rest_client:
            rest_stats = await measure_rest_latency(
                rest_client,
                "/api/journey/compile",
                method="POST",
                json_data=journey_def,
                iterations=ITERATIONS
            )
    except Exception as e:
        print(f"✗ REST test failed: {e}")
    
    # Print comparison
    if mcp_stats and rest_stats:
        print(f"\n{'Metric':<12} {'MCP (ms)':<15} {'REST (ms)':<15} {'Difference':<20} {'Winner':<10}")
        print("-"*80)
        metrics = ["avg", "median", "min", "max", "p95", "p99"]
        for metric in metrics:
            mcp_val = mcp_stats.get(metric, 0)
            rest_val = rest_stats.get(metric, 0)
            diff = mcp_val - rest_val
            diff_pct = (diff / rest_val * 100) if rest_val > 0 else 0
            winner = "MCP" if mcp_val < rest_val else "REST"
            print(f"{metric.upper():<12} {mcp_val:>10.2f}    {rest_val:>10.2f}    {diff:>+10.2f} ({diff_pct:>+6.1f}%)      {winner:<10}")
        
        overhead_ms = mcp_stats['avg'] - rest_stats['avg']
        overhead_pct = (overhead_ms / rest_stats['avg'] * 100) if rest_stats['avg'] > 0 else 0
        print("-"*80)
        print(f"MCP Overhead: {overhead_ms:+.2f}ms ({overhead_pct:+.1f}%)")
    
    return mcp_stats, rest_stats


async def compare_run_latency():
    """Compare journey.run latency between MCP and REST, excluding execution time."""
    print("\n" + "="*80)
    print("journey.run (Protocol Overhead Only)")
    print("="*80)
    
    journey_def = load_journey_manifest("example_journey_correct.json")
    expected_execution_time_ms = calculate_expected_execution_time(journey_def)
    
    # Compile journey in both servers
    mcp_journey_id = None
    rest_journey_id = None
    
    # Compile in MCP server
    if FastMCPClient is not None:
        try:
            async with FastMCPClient(MCP_SERVER_URL) as mcp_client:
                compile_result = await call_mcp_tool(mcp_client, "journey.compile", {"journey": journey_def})
                mcp_journey_id = extract_id_from_response(compile_result, "journeyId")
        except Exception:
            pass
    
    # Compile in REST server
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            compile_response = await call_rest_api(
                client,
                "/api/journey/compile",
                method="POST",
                json_data=journey_def
            )
            rest_journey_id = extract_id_from_response(compile_response, "journeyId")
    except Exception:
        pass
    
    if not mcp_journey_id and not rest_journey_id:
        print("✗ Failed to compile journey")
        return {}, {}
    
    mcp_total_stats = {}
    rest_total_stats = {}
    
    # Test MCP
    if FastMCPClient is not None and mcp_journey_id:
        try:
            async with FastMCPClient(MCP_SERVER_URL) as mcp_client:
                mcp_total_stats = await measure_mcp_latency(
                    mcp_client,
                    "journey.run",
                    {"journeyId": mcp_journey_id},
                    iterations=ITERATIONS
                )
        except Exception as e:
            print(f"✗ MCP test failed: {e}")
    
    # Test REST
    if rest_journey_id:
        try:
            async with httpx.AsyncClient(timeout=60.0) as rest_client:
                rest_total_stats = await measure_rest_run_latency(
                    rest_client,
                    rest_journey_id,
                    iterations=ITERATIONS
                )
        except Exception as e:
            print(f"✗ REST test failed: {e}")
    
    # Calculate protocol overhead by subtracting execution time
    mcp_stats = {}
    rest_stats = {}
    
    if mcp_total_stats:
        mcp_stats = {
            "min": max(0, mcp_total_stats['min'] - expected_execution_time_ms),
            "max": max(0, mcp_total_stats['max'] - expected_execution_time_ms),
            "avg": max(0, mcp_total_stats['avg'] - expected_execution_time_ms),
            "median": max(0, mcp_total_stats['median'] - expected_execution_time_ms),
            "stdev": mcp_total_stats['stdev'],
            "p95": max(0, mcp_total_stats['p95'] - expected_execution_time_ms),
            "p99": max(0, mcp_total_stats['p99'] - expected_execution_time_ms),
        }
    
    if rest_total_stats:
        rest_stats = {
            "min": max(0, rest_total_stats['min'] - expected_execution_time_ms),
            "max": max(0, rest_total_stats['max'] - expected_execution_time_ms),
            "avg": max(0, rest_total_stats['avg'] - expected_execution_time_ms),
            "median": max(0, rest_total_stats['median'] - expected_execution_time_ms),
            "stdev": rest_total_stats['stdev'],
            "p95": max(0, rest_total_stats['p95'] - expected_execution_time_ms),
            "p99": max(0, rest_total_stats['p99'] - expected_execution_time_ms),
        }
    
    # Print comparison
    if mcp_total_stats and rest_total_stats:
        print(f"\nTotal (with execution): MCP={mcp_total_stats['avg']:.2f}ms, REST={rest_total_stats['avg']:.2f}ms")
        print(f"Execution time: {expected_execution_time_ms:.2f}ms (subtracted)")
    
    if mcp_stats and rest_stats:
        print(f"\n{'Metric':<12} {'MCP (ms)':<15} {'REST (ms)':<15} {'Difference':<20} {'Winner':<10}")
        print("-"*80)
        metrics = ["avg", "median", "min", "max", "p95", "p99"]
        for metric in metrics:
            mcp_val = mcp_stats.get(metric, 0)
            rest_val = rest_stats.get(metric, 0)
            diff = mcp_val - rest_val
            diff_pct = (diff / rest_val * 100) if rest_val > 0 else 0
            winner = "MCP" if mcp_val < rest_val else "REST"
            print(f"{metric.upper():<12} {mcp_val:>10.2f}    {rest_val:>10.2f}    {diff:>+10.2f} ({diff_pct:>+6.1f}%)      {winner:<10}")
        
        overhead_ms = mcp_stats['avg'] - rest_stats['avg']
        overhead_pct = (overhead_ms / rest_stats['avg'] * 100) if rest_stats['avg'] > 0 else 0
        print("-"*80)
        print(f"MCP Protocol Overhead: {overhead_ms:+.2f}ms ({overhead_pct:+.1f}%)")
    
    return mcp_stats, rest_stats


async def compare_status_latency():
    """Compare journey.status latency between MCP and REST."""
    print("\n" + "="*80)
    print("journey.status")
    print("="*80)
    
    journey_def = load_journey_manifest("example_journey_correct.json")
    
    # Setup: compile and start runs in both servers
    mcp_journey_id = None
    mcp_run_id = None
    rest_journey_id = None
    rest_run_id = None
    
    # Setup MCP run
    if FastMCPClient is not None:
        try:
            async with FastMCPClient(MCP_SERVER_URL) as mcp_client:
                compile_result = await call_mcp_tool(mcp_client, "journey.compile", {"journey": journey_def})
                mcp_journey_id = extract_id_from_response(compile_result, "journeyId")
                
                if mcp_journey_id:
                    run_result = await call_mcp_tool(mcp_client, "journey.run", {"journeyId": mcp_journey_id})
                    mcp_run_id = extract_id_from_response(run_result, "runId")
        except Exception:
            pass
    
    # Setup REST run
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            compile_response = await call_rest_api(
                client,
                "/api/journey/compile",
                method="POST",
                json_data=journey_def
            )
            rest_journey_id = extract_id_from_response(compile_response, "journeyId")
            
            if rest_journey_id:
                run_response = await call_rest_api(
                    client,
                    "/api/journey/run",
                    method="POST",
                    json_data={"journeyId": rest_journey_id}
                )
                rest_run_id = extract_id_from_response(run_response, "runId")
    except Exception:
        pass
    
    if not mcp_run_id and not rest_run_id:
        print("✗ Failed to setup runs")
        return {}, {}
    
    await asyncio.sleep(0.5)  # Wait for runs to start
    
    mcp_stats = {}
    rest_stats = {}
    
    # Test MCP
    if FastMCPClient is not None and mcp_run_id:
        try:
            async with FastMCPClient(MCP_SERVER_URL) as mcp_client:
                mcp_stats = await measure_mcp_latency(
                    mcp_client,
                    "journey.status",
                    {"runId": mcp_run_id},
                    iterations=ITERATIONS
                )
        except Exception as e:
            print(f"✗ MCP test failed: {e}")
    
    # Test REST
    if rest_run_id:
        try:
            async with httpx.AsyncClient(timeout=30.0) as rest_client:
                rest_stats = await measure_rest_latency(
                    rest_client,
                    f"/api/journey/status/{rest_run_id}",
                    method="GET",
                    iterations=ITERATIONS
                )
        except Exception as e:
            print(f"✗ REST test failed: {e}")
    
    # Print comparison
    if mcp_stats and rest_stats:
        print(f"\n{'Metric':<12} {'MCP (ms)':<15} {'REST (ms)':<15} {'Difference':<20} {'Winner':<10}")
        print("-"*80)
        metrics = ["avg", "median", "min", "max", "p95", "p99"]
        for metric in metrics:
            mcp_val = mcp_stats.get(metric, 0)
            rest_val = rest_stats.get(metric, 0)
            diff = mcp_val - rest_val
            diff_pct = (diff / rest_val * 100) if rest_val > 0 else 0
            winner = "MCP" if mcp_val < rest_val else "REST"
            print(f"{metric.upper():<12} {mcp_val:>10.2f}    {rest_val:>10.2f}    {diff:>+10.2f} ({diff_pct:>+6.1f}%)      {winner:<10}")
        
        overhead_ms = mcp_stats['avg'] - rest_stats['avg']
        overhead_pct = (overhead_ms / rest_stats['avg'] * 100) if rest_stats['avg'] > 0 else 0
        print("-"*80)
        print(f"MCP Overhead: {overhead_ms:+.2f}ms ({overhead_pct:+.1f}%)")
    
    return mcp_stats, rest_stats


# ============================================================================
# Main
# ============================================================================

async def main():
    """Run all latency comparison tests."""
    print("="*80)
    print("MCP vs REST API Latency Comparison")
    print("="*80)
    
    # Check server availability
    servers_ok = True
    
    if FastMCPClient is None:
        print("⚠ MCP Client not available")
        servers_ok = False
    else:
        try:
            async with FastMCPClient(MCP_SERVER_URL) as client:
                await client.list_tools()
        except Exception:
            print("✗ MCP server not reachable")
            servers_ok = False
    
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{REST_API_URL}/health")
            response.raise_for_status()
    except Exception:
        print("✗ REST API not reachable")
        servers_ok = False
    
    if not servers_ok:
        return
    
    # Run comparison tests
    results = []
    results.append(("journey.compile", await compare_compile_latency()))
    results.append(("journey.run", await compare_run_latency()))
    results.append(("journey.status", await compare_status_latency()))
    
    # Summary
    print("\n" + "="*80)
    print("Summary")
    print("="*80)
    
    for test_name, (mcp_stats, rest_stats) in results:
        if mcp_stats and rest_stats:
            overhead_ms = mcp_stats['avg'] - rest_stats['avg']
            overhead_pct = (overhead_ms / rest_stats['avg'] * 100) if rest_stats['avg'] > 0 else 0
            print(f"{test_name:<20} MCP: {mcp_stats['avg']:>8.2f}ms  REST: {rest_stats['avg']:>8.2f}ms  Overhead: {overhead_ms:>+8.2f}ms ({overhead_pct:>+6.1f}%)")
    
    print("="*80)


if __name__ == "__main__":
    asyncio.run(main())

"""
Simple script to test if the MCP server is accessible and responding correctly.
Run this to diagnose connection issues before using MCP Inspector.
"""

import asyncio
import sys

try:
    from fastmcp import Client as FastMCPClient
    from fastmcp.exceptions import ToolError
except Exception:
    FastMCPClient = None
    ToolError = Exception

SERVER_URL = "http://localhost:8126/mcp"


async def test_server_connection():
    """Test if the server is accessible and responding."""
    print("=" * 60)
    print("Testing MCP Server Connection")
    print("=" * 60)
    print(f"Server URL: {SERVER_URL}\n")
    
    if FastMCPClient is None:
        print("  ✗ ERROR: fastmcp is not installed")
        print("  Install it with: pip install fastmcp")
        return False
    
    # Test 1: Check if server is reachable
    print("Test 1: Checking if server is reachable...")
    try:
        async with FastMCPClient(SERVER_URL) as client:
            # Try to list tools to verify connection
            tools = await client.list_tools()
            print(f"  ✓ Server responded successfully")
            print(f"  ✓ Found {len(tools)} tools:")
            
            # Extract tool names (handle both object and dict formats)
            tool_names = []
            for tool in tools:
                if hasattr(tool, 'name'):
                    tool_name = tool.name
                elif isinstance(tool, dict):
                    tool_name = tool.get('name', 'unknown')
                else:
                    tool_name = str(tool)
                tool_names.append(tool_name)
                print(f"    - {tool_name}")
            
            # Verify our three tools are present
            expected_tools = ["journey.compile", "journey.run", "journey.status"]
            missing = [t for t in expected_tools if t not in tool_names]
            
            if missing:
                print(f"  ⚠ Missing expected tools: {missing}")
            else:
                print(f"  ✓ All expected tools are available")
            
            print("\n" + "=" * 60)
            print("SUCCESS: Server is running and accessible!")
            print("=" * 60)
            print("\nYou can now connect MCP Inspector using:")
            print(f"  mcp-inspector {SERVER_URL}")
            print("\nOr use the web interface:")
            print("  https://inspector.modelcontextprotocol.io/")
            print(f"  (Enter: {SERVER_URL})")
            return True
            
    except Exception as e:
        error_type = type(e).__name__
        error_msg = str(e)
        
        print(f"  ✗ ERROR: {error_type}: {error_msg}")
        
        if "Connection" in error_type or "connect" in error_msg.lower():
            print("\nPossible causes:")
            print("  1. Server is not running")
            print("  2. Wrong URL (should be http://localhost:8126/mcp)")
            print("  3. Firewall is blocking the connection")
            print("\nTo start the server:")
            print("  cd mcp-server")
            print("  python server.py")
            print("  Or if using Docker: docker-compose up")
        elif "Timeout" in error_type or "timeout" in error_msg.lower():
            print("  Server might be running but not responding")
        
        return False


def main():
    """Main entry point."""
    try:
        success = asyncio.run(test_server_connection())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
        sys.exit(1)


if __name__ == "__main__":
    main()

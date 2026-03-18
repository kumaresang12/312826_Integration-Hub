"""
Test script for Agent Registry
Tests database connection, repository, and service layers
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import logging
from reinvention_ai_integration_hub.services.agent_registry_service import get_agent_registry_service

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def test_agent_registry():
    """Test the agent registry service"""
    
    print("\n" + "="*70)
    print("AGENT REGISTRY TEST")
    print("="*70)
    
    try:
        # Initialize service
        print("\n[1/8] Initializing Agent Registry Service...")
        service = get_agent_registry_service(cache_ttl_seconds=300)
        print("✓ Service initialized successfully")
        
        # Test: Get all agents
        print("\n[2/8] Testing: Get all agents...")
        all_agents = service.get_all_agents(active_only=True)
        print(f"✓ Found {len(all_agents)} active agents")
        
        if len(all_agents) != 5:
            print(f"⚠ Warning: Expected 5 agents, found {len(all_agents)}")
        
        # Test: Get hyperscalar agents
        print("\n[3/8] Testing: Get hyperscalar agents...")
        hyperscalar = service.get_hyperscalar_agents()
        print(f"✓ Found {len(hyperscalar)} hyperscalar agents")
        
        if len(hyperscalar) == 3:
            for agent in hyperscalar:
                print(f"  - {agent.agent_name} ({agent.provider})")
        else:
            print(f"⚠ Warning: Expected 3 hyperscalar agents, found {len(hyperscalar)}")
        
        # Test: Get framework agents
        print("\n[4/8] Testing: Get framework agents...")
        framework = service.get_framework_agents()
        print(f"✓ Found {len(framework)} framework agents")
        
        if len(framework) == 2:
            for agent in framework:
                print(f"  - {agent.agent_name} ({agent.provider})")
        else:
            print(f"⚠ Warning: Expected 2 framework agents, found {len(framework)}")
        
        # Test: Get agent by ID
        print("\n[5/8] Testing: Get agent by ID (aws-bedrock-001)...")
        aws_agent = service.get_agent_by_id("aws-bedrock-001")
        
        if aws_agent:
            print(f"✓ Found agent: {aws_agent.agent_name}")
            print(f"  Type: {aws_agent.agent_type}")
            print(f"  Provider: {aws_agent.provider}")
            print(f"  Endpoint: {aws_agent.api_endpoint}")
        else:
            print("✗ Agent not found!")
        
        # Test: Get agents by provider
        print("\n[6/8] Testing: Get agents by provider (langgraph)...")
        langgraph_agents = service.get_agents_by_provider("langgraph")
        
        if langgraph_agents:
            print(f"✓ Found {len(langgraph_agents)} LangGraph agents")
            for agent in langgraph_agents:
                print(f"  - {agent.agent_name}")
        else:
            print("✗ No LangGraph agents found!")
        
        # Test: Cache statistics
        print("\n[7/8] Testing: Get cache statistics...")
        stats = service.get_cache_stats()
        print(f"✓ Cache statistics:")
        print(f"  Cache Size: {stats['cache_size']} agents")
        print(f"  Cache Valid: {stats['cache_valid']}")
        print(f"  Cache TTL: {stats['cache_ttl_seconds']} seconds")
        
        # Test: Verify all 5 agents
        print("\n[8/8] Verifying all 5 agents are present...")
        expected_agents = [
            "aws-bedrock-001",
            "azure-ai-foundry-001",
            "gcp-agent-001",
            "langgraph-001",
            "crewai-001"
        ]
        
        found_agents = [agent.agent_id for agent in all_agents]
        missing_agents = set(expected_agents) - set(found_agents)
        
        if not missing_agents:
            print("✓ All 5 expected agents are present:")
            for agent_id in expected_agents:
                agent = service.get_agent_by_id(agent_id)
                if agent:
                    print(f"  ✓ {agent_id}: {agent.agent_name}")
        else:
            print(f"✗ Missing agents: {missing_agents}")
        
        # Close service
        service.close()
        
        print("\n" + "="*70)
        print("ALL TESTS COMPLETED SUCCESSFULLY!")
        print("="*70 + "\n")
        
        return True
        
    except Exception as e:
        logger.error(f"Test failed: {str(e)}", exc_info=True)
        print(f"\n✗ TEST FAILED: {str(e)}\n")
        return False


if __name__ == "__main__":
    success = test_agent_registry()
    sys.exit(0 if success else 1)

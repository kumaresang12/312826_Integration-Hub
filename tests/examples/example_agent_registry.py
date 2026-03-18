"""
Example usage of the Agent Registry Service
Demonstrates how to interact with the in-memory agent registry
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from reinvention_ai_integration_hub.services.agent_registry_service import get_agent_registry_service
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def main():
    """Example usage of agent registry service"""
    
    # Get singleton instance of the agent registry service
    # Cache TTL is set to 300 seconds (5 minutes) by default
    service = get_agent_registry_service(cache_ttl_seconds=300)
    
    print("\n" + "="*70)
    print("AGENT REGISTRY SERVICE - EXAMPLE USAGE")
    print("="*70)
    
    # 1. Get all agents
    print("\n1. Fetching all agents from registry...")
    all_agents = service.get_all_agents(active_only=True)
    print(f"   Found {len(all_agents)} active agents")
    for agent in all_agents:
        print(f"   - {agent.agent_name} ({agent.provider})")
    
    # 2. Get hyperscalar agents
    print("\n2. Fetching hyperscalar agents...")
    hyperscalar_agents = service.get_hyperscalar_agents(active_only=True)
    print(f"   Found {len(hyperscalar_agents)} hyperscalar agents:")
    for agent in hyperscalar_agents:
        print(f"   - {agent.agent_name}")
        print(f"     Provider: {agent.provider}")
        print(f"     Endpoint: {agent.api_endpoint}")
        print(f"     Config: {agent.config_json}")
    
    # 3. Get framework agents
    print("\n3. Fetching framework agents...")
    framework_agents = service.get_framework_agents(active_only=True)
    print(f"   Found {len(framework_agents)} framework agents:")
    for agent in framework_agents:
        print(f"   - {agent.agent_name}")
        print(f"     Provider: {agent.provider}")
        print(f"     Endpoint: {agent.api_endpoint}")
        print(f"     Config: {agent.config_json}")
    
    # 4. Get specific agent by ID
    print("\n4. Fetching specific agent by ID...")
    aws_agent = service.get_agent_by_id("aws-bedrock-001")
    if aws_agent:
        print(f"   Agent: {aws_agent.agent_name}")
        print(f"   Type: {aws_agent.agent_type}")
        print(f"   Provider: {aws_agent.provider}")
        print(f"   API Endpoint: {aws_agent.api_endpoint}")
        print(f"   API Key Required: {aws_agent.api_key_required}")
        print(f"   Configuration:")
        for key, value in aws_agent.config_json.items():
            print(f"     - {key}: {value}")
    
    # 5. Get agents by provider
    print("\n5. Fetching agents by provider (langgraph)...")
    langgraph_agents = service.get_agents_by_provider("langgraph", active_only=True)
    print(f"   Found {len(langgraph_agents)} LangGraph agents:")
    for agent in langgraph_agents:
        print(f"   - {agent.agent_name}")
    
    # 6. Get cache statistics
    print("\n6. Cache Statistics:")
    stats = service.get_cache_stats()
    print(f"   Cache Size: {stats['cache_size']} agents")
    print(f"   Cache Valid: {stats['cache_valid']}")
    print(f"   Cache Timestamp: {stats['cache_timestamp']}")
    print(f"   Cache TTL: {stats['cache_ttl_seconds']} seconds")
    
    print("\n" + "="*70)
    print("Example completed successfully!")
    print("="*70 + "\n")
    
    # Close the service
    service.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logger.error(f"Error running example: {str(e)}", exc_info=True)
        sys.exit(1)

"""
A2A SDK Adapter Module

This module provides adapters to bridge between the existing custom A2A types
and the official a2a-sdk types. It enables gradual migration to the SDK while
maintaining backward compatibility with existing code.

Key conversions:
- A2AAgentCard (custom) <-> AgentCard (SDK)
- A2AAgentSkill (custom) <-> AgentSkill (SDK)
- A2AAgentCapabilities (custom) <-> AgentCapabilities (SDK)
- A2AAgentProvider (custom) <-> AgentProvider (SDK)
"""

from typing import List, Optional, Dict, Any
import logging

# SDK imports
try:
    from a2a.types import (
        AgentCard as SDKAgentCard,
        AgentSkill as SDKAgentSkill,
        AgentCapabilities as SDKAgentCapabilities,
        AgentProvider as SDKAgentProvider,
    )
    SDK_AVAILABLE = True
except ImportError:
    SDK_AVAILABLE = False
    SDKAgentCard = None
    SDKAgentSkill = None
    SDKAgentCapabilities = None
    SDKAgentProvider = None

# Custom types (existing implementation)
try:
    # When running from tests with sys.path including src/
    from reinvention_ai_integration_hub.models.a2a_protocol import (
        A2AAgentCard,
        A2AAgentSkill,
        A2AAgentCapabilities,
        A2AAgentProvider,
    )
except ImportError:
    # When running directly from reinvention_ai_integration_hub directory
    from models.a2a_protocol import (
        A2AAgentCard,
        A2AAgentSkill,
        A2AAgentCapabilities,
        A2AAgentProvider,
    )

logger = logging.getLogger(__name__)


class A2ASDKAdapter:
    """
    Adapter class for converting between custom A2A types and SDK types.
    
    This enables using the official a2a-sdk while maintaining backward
    compatibility with existing code that uses custom types.
    
    Usage:
        adapter = A2ASDKAdapter()
        
        # Convert custom card to SDK format
        sdk_card = adapter.to_sdk_agent_card(custom_card)
        
        # Convert SDK card to custom format
        custom_card = adapter.from_sdk_agent_card(sdk_card)
    """
    
    def __init__(self):
        if not SDK_AVAILABLE:
            logger.warning(
                "a2a-sdk not installed. Install with: pip install a2a-sdk[http-server]"
            )
    
    @property
    def is_sdk_available(self) -> bool:
        """Check if the SDK is available."""
        return SDK_AVAILABLE
    
    # =========================================================================
    # SKILL CONVERSIONS
    # =========================================================================
    
    def to_sdk_skill(self, skill: A2AAgentSkill) -> Optional[SDKAgentSkill]:
        """
        Convert custom A2AAgentSkill to SDK AgentSkill.
        
        Args:
            skill: Custom skill model
            
        Returns:
            SDK AgentSkill or None if SDK not available
        """
        if not SDK_AVAILABLE:
            return None
        
        return SDKAgentSkill(
            id=skill.id,
            name=skill.name,
            description=skill.description,
            tags=skill.tags,
            inputModes=skill.inputModes,
            outputModes=skill.outputModes,
            examples=skill.examples or [],
        )
    
    def from_sdk_skill(self, sdk_skill: SDKAgentSkill) -> A2AAgentSkill:
        """
        Convert SDK AgentSkill to custom A2AAgentSkill.
        
        Args:
            sdk_skill: SDK skill model
            
        Returns:
            Custom A2AAgentSkill
        """
        return A2AAgentSkill(
            id=sdk_skill.id,
            name=sdk_skill.name,
            description=sdk_skill.description or "",
            tags=list(sdk_skill.tags) if sdk_skill.tags else [],
            inputModes=list(sdk_skill.inputModes) if sdk_skill.inputModes else ["text/plain"],
            outputModes=list(sdk_skill.outputModes) if sdk_skill.outputModes else ["text/plain"],
            examples=list(sdk_skill.examples) if sdk_skill.examples else [],
        )
    
    # =========================================================================
    # CAPABILITIES CONVERSIONS
    # =========================================================================
    
    def to_sdk_capabilities(
        self, capabilities: A2AAgentCapabilities
    ) -> Optional[SDKAgentCapabilities]:
        """
        Convert custom A2AAgentCapabilities to SDK AgentCapabilities.
        
        Args:
            capabilities: Custom capabilities model
            
        Returns:
            SDK AgentCapabilities or None if SDK not available
        """
        if not SDK_AVAILABLE:
            return None
        
        return SDKAgentCapabilities(
            streaming=capabilities.streaming,
            pushNotifications=capabilities.pushNotifications,
            stateTransitionHistory=capabilities.stateTransitionHistory,
        )
    
    def from_sdk_capabilities(
        self, sdk_caps: SDKAgentCapabilities
    ) -> A2AAgentCapabilities:
        """
        Convert SDK AgentCapabilities to custom A2AAgentCapabilities.
        
        Args:
            sdk_caps: SDK capabilities model
            
        Returns:
            Custom A2AAgentCapabilities
        """
        return A2AAgentCapabilities(
            streaming=sdk_caps.streaming if sdk_caps.streaming else False,
            pushNotifications=sdk_caps.pushNotifications if sdk_caps.pushNotifications else False,
            stateTransitionHistory=sdk_caps.stateTransitionHistory if sdk_caps.stateTransitionHistory else False,
        )
    
    # =========================================================================
    # PROVIDER CONVERSIONS
    # =========================================================================
    
    def to_sdk_provider(
        self, provider: Optional[A2AAgentProvider]
    ) -> Optional[SDKAgentProvider]:
        """
        Convert custom A2AAgentProvider to SDK AgentProvider.
        
        Args:
            provider: Custom provider model
            
        Returns:
            SDK AgentProvider or None
        """
        if not SDK_AVAILABLE or provider is None:
            return None
        
        return SDKAgentProvider(
            organization=provider.organization,
            url=provider.url,
        )
    
    def from_sdk_provider(
        self, sdk_provider: Optional[SDKAgentProvider]
    ) -> Optional[A2AAgentProvider]:
        """
        Convert SDK AgentProvider to custom A2AAgentProvider.
        
        Args:
            sdk_provider: SDK provider model
            
        Returns:
            Custom A2AAgentProvider or None
        """
        if sdk_provider is None:
            return None
        
        return A2AAgentProvider(
            organization=sdk_provider.organization,
            url=sdk_provider.url,
        )
    
    # =========================================================================
    # AGENT CARD CONVERSIONS
    # =========================================================================
    
    def to_sdk_agent_card(self, card: A2AAgentCard) -> Optional[SDKAgentCard]:
        """
        Convert custom A2AAgentCard to SDK AgentCard.
        
        This is the primary conversion for agent discovery and matching.
        The SDK AgentCard is used by A2ACardResolver and A2AClient.
        
        Args:
            card: Custom agent card model
            
        Returns:
            SDK AgentCard or None if SDK not available
        """
        if not SDK_AVAILABLE:
            return None
        
        # Convert skills
        sdk_skills = [
            self.to_sdk_skill(skill) 
            for skill in card.skills
        ]
        
        # Get primary URL
        url = card.get_primary_url() or ""
        
        return SDKAgentCard(
            name=card.name,
            description=card.description,
            url=url,
            version=card.version,
            skills=[s for s in sdk_skills if s is not None],
            capabilities=self.to_sdk_capabilities(card.capabilities),
            provider=self.to_sdk_provider(card.provider),
            defaultInputModes=card.defaultInputModes,
            defaultOutputModes=card.defaultOutputModes,
            documentationUrl=card.documentationUrl,
        )
    
    def from_sdk_agent_card(self, sdk_card: SDKAgentCard) -> A2AAgentCard:
        """
        Convert SDK AgentCard to custom A2AAgentCard.
        
        Used when receiving agent cards from remote agents via
        the A2ACardResolver.
        
        Args:
            sdk_card: SDK agent card model
            
        Returns:
            Custom A2AAgentCard
        """
        # Convert skills
        skills = [
            self.from_sdk_skill(skill)
            for skill in (sdk_card.skills or [])
        ]
        
        # Convert capabilities
        capabilities = self.from_sdk_capabilities(sdk_card.capabilities) \
            if sdk_card.capabilities else A2AAgentCapabilities()
        
        # Convert provider
        provider = self.from_sdk_provider(sdk_card.provider)
        
        return A2AAgentCard(
            name=sdk_card.name,
            description=sdk_card.description or "",
            url=sdk_card.url,
            version=sdk_card.version or "1.0.0",
            skills=skills,
            capabilities=capabilities,
            provider=provider,
            defaultInputModes=list(sdk_card.defaultInputModes) if sdk_card.defaultInputModes else ["text/plain"],
            defaultOutputModes=list(sdk_card.defaultOutputModes) if sdk_card.defaultOutputModes else ["text/plain"],
            documentationUrl=sdk_card.documentationUrl,
        )
    
    # =========================================================================
    # BATCH CONVERSIONS
    # =========================================================================
    
    def to_sdk_agent_cards(
        self, cards: List[A2AAgentCard]
    ) -> List[SDKAgentCard]:
        """
        Convert multiple custom agent cards to SDK format.
        
        Args:
            cards: List of custom agent cards
            
        Returns:
            List of SDK agent cards (empty if SDK not available)
        """
        if not SDK_AVAILABLE:
            return []
        
        return [
            self.to_sdk_agent_card(card) 
            for card in cards 
            if self.to_sdk_agent_card(card) is not None
        ]
    
    def from_sdk_agent_cards(
        self, sdk_cards: List[SDKAgentCard]
    ) -> List[A2AAgentCard]:
        """
        Convert multiple SDK agent cards to custom format.
        
        Args:
            sdk_cards: List of SDK agent cards
            
        Returns:
            List of custom agent cards
        """
        return [self.from_sdk_agent_card(card) for card in sdk_cards]


# Module-level singleton for convenience
_adapter_instance: Optional[A2ASDKAdapter] = None


def get_sdk_adapter() -> A2ASDKAdapter:
    """
    Get the singleton SDK adapter instance.
    
    Returns:
        A2ASDKAdapter instance
    """
    global _adapter_instance
    if _adapter_instance is None:
        _adapter_instance = A2ASDKAdapter()
    return _adapter_instance

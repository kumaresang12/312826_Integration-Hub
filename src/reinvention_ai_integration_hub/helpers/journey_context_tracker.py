"""
Journey Context Tracker
Stateless tracker - extracts current step from conversation history
No state needed since we parse the full conversation each time
"""

import re
import logging
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)


class JourneyContextTracker:
    """
    Stateless journey building context tracker
    
    Strategy:
    - Parse conversation history from request payload
    - Find the LAST/LATEST step mentioned across all messages
    - Default to "Step 1: Client Context" if no steps found yet
    - Return event immediately (no streaming accumulation needed)
    
    This works because:
    - Server is stateless
    - Each request contains full conversation history
    - We always know what step we're on from history
    
    Usage:
        tracker = JourneyContextTracker()
        
        # Parse conversation history from request
        context_event = tracker.get_current_step_from_conversation(messages)
        if context_event:
            yield context_event  # Emit at start of response
    """
    
    DEFAULT_STEP = {
        "step_num": 1,
        "step_name": "Client Context",
        "step_description": "Foundation context about the client, their business, objectives, and transformation requirements",
        "phase_num": 1,
        "phase_name": "Discovery & Assessment",
    }
    
    @staticmethod
    def get_current_step_from_conversation(messages: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """
        Extract the current step from conversation history (stateless)
        
        Strategy:
        1. Concatenate ALL messages (user + assistant) into one text
        2. Find the LAST/LATEST step mentioned
        3. Default to "Step 1: Client Context" if no steps found
        
        Args:
            messages: List of conversation messages [{"role": "user/assistant", "content": "..."}]
        
        Returns:
            Event dict: {"type": "journey_building_context", "current_step": N, "step_name": "..."}
        """
        if not messages:
            d = JourneyContextTracker.DEFAULT_STEP
            return JourneyContextTracker._build_event(
                d["step_num"], d["step_name"], d["step_description"],
                phase_num=d["phase_num"], phase_name=d["phase_name"],
            )
        
        # Concatenate all message content (SKIP system messages - they contain examples)
        full_conversation = ""
        for msg in messages:
            # Handle both dict and Pydantic object
            if isinstance(msg, dict):
                role = msg.get("role", "")
                content = msg.get("content", "")
            else:
                # Pydantic ChatMessage object
                role = getattr(msg, "role", "")
                content = getattr(msg, "content", "")
            
            # ✅ SKIP system messages (they contain example steps in prompts)
            # Only look at user and assistant messages (actual conversation)
            if role != "system" and isinstance(content, str):
                full_conversation += content + "\n"
        
        # Find the latest step mentioned
        latest_step = JourneyContextTracker._find_latest_step_in_text(full_conversation)
        
        if latest_step:
            logger.info(f"Journey context: Found Step {latest_step['step_num']}: {latest_step['step_name']}")
            
            # Check if this is "Client Context" step - use default description
            step_description = latest_step.get("step_description")
            if "client context" in latest_step["step_name"].lower():
                step_description = JourneyContextTracker.DEFAULT_STEP["step_description"]
                logger.info("Using default description for Client Context step")
            
            return JourneyContextTracker._build_event(
                latest_step["step_num"],
                latest_step["step_name"],
                step_description,
                phase_num=latest_step.get("phase_num"),
                phase_name=latest_step.get("phase_name"),
            )
        else:
            # No steps found → Default to Step 1 with default description
            logger.info("Journey context: No steps found, defaulting to Step 1: Client Context")
            d = JourneyContextTracker.DEFAULT_STEP
            return JourneyContextTracker._build_event(
                d["step_num"], d["step_name"], d["step_description"],
                phase_num=d["phase_num"], phase_name=d["phase_name"],
            )
    
    @staticmethod
    def _find_phase_for_step(text: str, step_match_start: int) -> Optional[Dict[str, Any]]:
        """
        Look backwards from a step match position to find the nearest
        ``Phase N: Name`` that applies to this step.

        Handles two formats:
        - Confirmed list: ``✅ Phase 2: Discovery | Step 2: ...``
        - Proposal:  a ``Phase N: Name`` line appearing before ``Step N: ...``
        """
        text_before_step = text[:step_match_start]

        # Format 1: same-line  "Phase N: Name | Step N: ..."
        # Look at the line containing (or just before) the step match
        inline_pattern = r'Phase\s*(\d+)\s*:\s*([^|\n✅✓]+?)\s*\|\s*$'
        inline_match = re.search(inline_pattern, text_before_step, re.IGNORECASE)
        if inline_match:
            return {
                "phase_num": int(inline_match.group(1)),
                "phase_name": inline_match.group(2).strip().rstrip('.,;:—–-*'),
            }

        # Format 2: preceding line  "Phase N: Name" on its own line
        line_pattern = r'Phase\s*(\d+)\s*:\s*([^\n✅✓]+?)(?=\s*\n)'
        all_phase_matches = list(re.finditer(line_pattern, text_before_step, re.IGNORECASE))
        if all_phase_matches:
            last = all_phase_matches[-1]
            return {
                "phase_num": int(last.group(1)),
                "phase_name": last.group(2).strip().rstrip('.,;:—–-*'),
            }

        return None

    @staticmethod
    def _find_latest_step_in_text(text: str) -> Optional[Dict[str, Any]]:
        """
        Find the LAST step mentioned in text along with its description and phase.
        
        Returns:
            {"step_num": N, "step_name": "...", "step_description": "...",
             "phase_num": M, "phase_name": "..."} or None
        """
        detailed_pattern = r'Step\s*:?\s*(\d+)\s*:\s*([^✅✓\n\r]+?)(?=\s*[✅✓]|\s+Step\s+\d+:|\s+—|\s+Now\s+let|\s+This\s+step|\s+Does\s+this|\s+Would\s+you|\s+Next,|[.!?]\s+[A-Z]|\n|$)'
        
        all_matches = list(re.finditer(detailed_pattern, text, re.IGNORECASE))
        
        if all_matches:
            last_match = all_matches[-1]
            step_num = int(last_match.group(1))
            step_name = last_match.group(2).strip()
            
            step_name = re.sub(r'\s+', ' ', step_name)
            step_name = step_name.rstrip('.,;:—–-*')
            step_name = re.sub(r'^\s*[-—–*]+\s*', '', step_name)
            step_name = re.sub(r'\s*[-—–*]+\s*$', '', step_name)
            
            if len(step_name) > 80:
                step_name = step_name[:77] + "..."
            
            # Extract description
            step_description = None
            match_end = last_match.end()
            remaining_text = text[match_end:].strip()
            
            desc_patterns = [
                r'^[.\s]*This step (?:would|will|should|could)\s+(.+?)(?=\n\n|Does this|Would you|Next,|Step \d+:|$)',
                r'^\s*\n\s*(.+?)(?=\n\n|Does this|Would you|Next,|Step \d+:|$)',
                r'^\s*[—–-]\s*(.+?)(?=\n\n|Does this|Would you|Next,|Step \d+:|$)',
            ]
            
            for pattern in desc_patterns:
                desc_match = re.search(pattern, remaining_text, re.IGNORECASE | re.DOTALL)
                if desc_match:
                    step_description = desc_match.group(1).strip()
                    step_description = re.sub(r'\s+', ' ', step_description)
                    step_description = step_description.rstrip('.,;:')
                    if len(step_description) > 1000:
                        step_description = step_description[:997] + "..."
                    break
            
            result = {"step_num": step_num, "step_name": step_name}
            if step_description:
                result["step_description"] = step_description

            # Extract phase info for this step
            phase_info = JourneyContextTracker._find_phase_for_step(
                text, last_match.start()
            )
            if phase_info:
                result["phase_num"] = phase_info["phase_num"]
                result["phase_name"] = phase_info["phase_name"]
            
            return result
        
        # Fallback: Find just step numbers (no names)
        simple_pattern = r'Step\s*:?\s*(\d+)'
        all_simple_matches = list(re.finditer(simple_pattern, text, re.IGNORECASE))
        
        if all_simple_matches:
            last_match = all_simple_matches[-1]
            step_num = int(last_match.group(1))
            result = {"step_num": step_num, "step_name": f"Step {step_num}"}
            phase_info = JourneyContextTracker._find_phase_for_step(
                text, last_match.start()
            )
            if phase_info:
                result["phase_num"] = phase_info["phase_num"]
                result["phase_name"] = phase_info["phase_name"]
            return result
        
        return None
    
    @staticmethod
    def _build_event(
        step_num: int,
        step_name: str,
        step_description: Optional[str] = None,
        phase_num: Optional[int] = None,
        phase_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Build the journey context event"""
        event = {
            "type": "journey_building_context",
            "current_step": step_num,
            "step_name": step_name,
            "step_full_name": f"Step {step_num}: {step_name}",
        }
        if step_description:
            event["step_description"] = step_description
        if phase_num is not None:
            event["phase_num"] = phase_num
        if phase_name:
            event["phase_name"] = phase_name
        return event

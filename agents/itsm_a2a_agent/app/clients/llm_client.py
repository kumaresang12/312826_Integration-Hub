"""LiteLLM client for LLM operations via proxy."""

from typing import List, Dict, Any, Optional
import httpx
from ..config import settings


class LLMClient:
    """Client for LiteLLM proxy (Claude Sonnet via Bedrock)."""
    
    def __init__(self):
        self.api_url = settings.llm_api_url.rstrip("/")
        self.api_key = settings.llm_api_key
        self.model = settings.llm_model
        self.temperature = settings.llm_temperature
        self.max_tokens = settings.llm_max_tokens
        self.timeout = settings.llm_timeout
        
        self.headers = {
            "Content-Type": "application/json",
        }
        if self.api_key:
            self.headers["Authorization"] = f"Bearer {self.api_key}"
    
    async def complete(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Send completion request to LiteLLM proxy.
        
        Args:
            messages: List of message dicts with role and content
            temperature: Override default temperature
            max_tokens: Override default max tokens
            
        Returns:
            Dict with success, response text, usage stats
        """
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature if temperature is not None else self.temperature,
            "max_tokens": max_tokens if max_tokens is not None else self.max_tokens,
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.api_url}/v1/chat/completions",
                    headers=self.headers,
                    json=payload,
                    timeout=self.timeout,
                )
                response.raise_for_status()
                data = response.json()
                
                return {
                    "success": True,
                    "response": data["choices"][0]["message"]["content"],
                    "usage": data.get("usage", {}),
                    "model": self.model,
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "model": self.model,
            }
    
    async def summarize_incident(
        self,
        incident: Dict[str, Any],
        kb_articles: List[Dict[str, Any]],
        previous_feedback: Optional[str] = None,
    ) -> str:
        """
        Summarize incident with KB article context.
        
        Args:
            incident: Incident data dict
            kb_articles: List of KB articles
            previous_feedback: Feedback from previous iteration (if any)
            
        Returns:
            Summary text
        """
        # Build KB articles context
        kb_context = "\n\n".join([
            f"**{i+1}. {article.get('number', 'N/A')} - {article.get('short_description', 'N/A')}**\n{article.get('text', 'No content')[:500]}..."
            for i, article in enumerate(kb_articles[:3])
        ]) if kb_articles else "No relevant KB articles found."
        
        feedback_context = ""
        if previous_feedback:
            feedback_context = f"\n\n**Previous Attempt Feedback:**\n{previous_feedback}\n\nPlease address the above feedback in your summary."
        
        system_prompt = """You are an IT Service Management expert. Your task is to provide a clear, concise summary of incidents for human review."""
        
        user_prompt = f"""Analyze this ServiceNow incident and provide a comprehensive summary:

**Incident Details:**
- Number: {incident.get('number', 'N/A')}
- Priority: {incident.get('priority', 'N/A')}
- State: {incident.get('state', 'N/A')}
- Short Description: {incident.get('short_description', 'N/A')}
- Description: {incident.get('description', 'No description provided')}
- Assigned To: {incident.get('assigned_to', 'Unassigned')}
- Created: {incident.get('sys_created_on', 'N/A')}

**Relevant Knowledge Base Articles:**
{kb_context}
{feedback_context}

**Instructions:**
1. Summarize the incident's priority, symptoms, and potential impact
2. Highlight key information from relevant KB articles
3. Identify the type of issue (performance, availability, functionality, etc.)
4. Keep the summary concise but informative (3-5 paragraphs)

Provide your summary now:"""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        
        result = await self.complete(messages)
        
        if result["success"]:
            return result["response"]
        else:
            return f"Error generating summary: {result.get('error', 'Unknown error')}"
    
    async def propose_resolution(
        self,
        incident: Dict[str, Any],
        kb_articles: List[Dict[str, Any]],
        similar_incidents: List[Dict[str, Any]],
        previous_feedback: Optional[str] = None,
    ) -> str:
        """
        Propose operational fix for the incident.
        
        Args:
            incident: Incident data dict
            kb_articles: List of KB articles
            similar_incidents: List of similar resolved incidents
            previous_feedback: Feedback from previous iteration (if any)
            
        Returns:
            Resolution proposal text
        """
        kb_context = "\n".join([
            f"{i+1}. {article.get('number', 'N/A')}: {article.get('short_description', 'N/A')}"
            for i, article in enumerate(kb_articles[:3])
        ]) if kb_articles else "None found."
        
        similar_context = "\n".join([
            f"{i+1}. {inc.get('number', 'N/A')}: {inc.get('short_description', 'N/A')} - Resolution: {inc.get('resolution_notes', 'N/A')}"
            for i, inc in enumerate(similar_incidents[:3])
        ]) if similar_incidents else "None found."
        
        feedback_context = ""
        if previous_feedback:
            feedback_context = f"\n\n**Previous Attempt Feedback:**\n{previous_feedback}\n\nPlease address the above feedback in your resolution proposal."
        
        system_prompt = """You are an IT Service Management expert specializing in operational incident resolution. Focus on practical, actionable operational fixes."""
        
        user_prompt = f"""Analyze this incident and propose an operational resolution strategy:

**Incident:**
- Number: {incident.get('number', 'N/A')}
- Priority: {incident.get('priority', 'N/A')}
- Description: {incident.get('description', 'No description')}

**Related KB Articles:**
{kb_context}

**Similar Resolved Incidents:**
{similar_context}
{feedback_context}

**Task:**
Propose a step-by-step operational fix focusing on ONE of these approaches:
1. **Restart Service** - If related to service/process failure
2. **Update Configuration** - If related to misconfiguration
3. **Clear Cache** - If related to stale data/caching issues
4. **Scale Resources** - If related to capacity/performance
5. **Check Logs** - If root cause needs investigation

**Format your response as:**

**Recommended Fix Type:** [Choose one from above]

**Root Cause Analysis:**
[Brief analysis of what's causing the issue]

**Step-by-Step Resolution:**
1. [First action]
2. [Second action]
3. [Verification step]

**Expected Outcome:**
[What should happen after applying the fix]

**Rollback Plan:**
[How to revert if fix doesn't work]

Provide your resolution proposal now:"""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        
        result = await self.complete(messages)
        
        if result["success"]:
            return result["response"]
        else:
            return f"Error generating resolution: {result.get('error', 'Unknown error')}"

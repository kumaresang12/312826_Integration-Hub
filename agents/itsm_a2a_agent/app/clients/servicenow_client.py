"""ServiceNow API client with logging."""

import time
from typing import Dict, List, Optional
import httpx
from ..config import settings
from ..models.servicenow import Incident, KBArticle, SimilarIncident


class IncidentNotFoundError(Exception):
    """Raised when incident is not found in ServiceNow."""
    pass


class ServiceNowClient:
    """Async client for ServiceNow REST API with Basic Auth."""
    
    def __init__(self):
        self.base_url = settings.servicenow_instance_url.rstrip("/")
        self.auth = (settings.servicenow_username, settings.servicenow_password)
        self.headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        self._log_callback = None
    
    def set_log_callback(self, callback):
        """Set callback function for API logging."""
        self._log_callback = callback
    
    def _log_api_call(
        self,
        method: str,
        endpoint: str,
        status_code: int,
        duration_ms: float,
        error: Optional[str] = None,
    ):
        """Log API call via callback if set."""
        if self._log_callback:
            self._log_callback(method, endpoint, status_code, duration_ms, error)
    
    async def get_incident(self, number: str) -> Incident:
        """
        Fetch incident by number from ServiceNow.
        
        Args:
            number: Incident number (e.g., INC0010001)
            
        Returns:
            Incident model
            
        Raises:
            IncidentNotFoundError: If incident not found (404)
        """
        endpoint = "/api/now/table/incident"
        params = {
            "sysparm_query": f"number={number}",
            "sysparm_display_value": "true",
            "sysparm_fields": "number,short_description,description,priority,state,assigned_to,sys_created_on,sys_updated_on,sys_id",
            "sysparm_limit": "1",
        }
        
        start_time = time.time()
        error_msg = None
        status_code = 0
        
        try:
            async with httpx.AsyncClient(base_url=self.base_url, auth=self.auth) as client:
                response = await client.get(
                    endpoint,
                    params=params,
                    headers=self.headers,
                    timeout=30.0,
                )
                status_code = response.status_code
                duration_ms = (time.time() - start_time) * 1000
                
                if response.status_code == 404:
                    error_msg = f"Incident {number} not found"
                    self._log_api_call("GET", endpoint, status_code, duration_ms, error_msg)
                    raise IncidentNotFoundError(error_msg)
                
                response.raise_for_status()
                
                # Check if response has content before parsing JSON
                response_text = response.text
                if not response_text or response_text.strip() == "":
                    error_msg = f"Empty response from ServiceNow for incident {number}"
                    self._log_api_call("GET", endpoint, status_code, duration_ms, error_msg)
                    raise IncidentNotFoundError(error_msg)
                
                # Check if ServiceNow instance is hibernating (returns HTML instead of JSON)
                if response_text.strip().startswith("<"):
                    if "hibernating" in response_text.lower():
                        error_msg = "ServiceNow instance is hibernating. Please wake it up by visiting the instance URL in your browser."
                    else:
                        error_msg = "ServiceNow returned HTML instead of JSON. Check if the instance URL and API endpoint are correct."
                    self._log_api_call("GET", endpoint, status_code, duration_ms, error_msg)
                    raise ValueError(error_msg)
                
                try:
                    data = response.json()
                except Exception as json_err:
                    error_msg = f"Invalid JSON response: {str(json_err)} - Response: {response_text[:200]}"
                    self._log_api_call("GET", endpoint, status_code, duration_ms, error_msg)
                    raise ValueError(error_msg)
                
                if not data.get("result") or len(data["result"]) == 0:
                    error_msg = f"Incident {number} not found in results"
                    self._log_api_call("GET", endpoint, status_code, duration_ms, error_msg)
                    raise IncidentNotFoundError(error_msg)
                
                incident_data = data["result"][0]
                self._log_api_call("GET", endpoint, status_code, duration_ms)
                
                return Incident(**incident_data)
                
        except IncidentNotFoundError:
            raise
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            error_msg = str(e)
            self._log_api_call("GET", endpoint, status_code or 0, duration_ms, error_msg)
            raise
    
    async def search_kb_articles(
        self, 
        query: str, 
        limit: int = 3
    ) -> List[KBArticle]:
        """
        Search Knowledge Base articles matching query.
        
        Args:
            query: Search query text
            limit: Maximum number of articles to return (default 3)
            
        Returns:
            List of KB articles
        """
        endpoint = "/api/now/table/kb_knowledge"
        params = {
            "sysparm_query": f"textLIKE{query}^ORshort_descriptionLIKE{query}",
            "sysparm_limit": str(limit),
            "sysparm_fields": "number,short_description,text,wiki,sys_id",
        }
        
        start_time = time.time()
        error_msg = None
        status_code = 0
        
        try:
            async with httpx.AsyncClient(base_url=self.base_url, auth=self.auth) as client:
                response = await client.get(
                    endpoint,
                    params=params,
                    headers=self.headers,
                    timeout=30.0,
                )
                status_code = response.status_code
                duration_ms = (time.time() - start_time) * 1000
                
                response.raise_for_status()
                data = response.json()
                
                self._log_api_call("GET", endpoint, status_code, duration_ms)
                
                articles = []
                for item in data.get("result", []):
                    try:
                        articles.append(KBArticle(**item))
                    except Exception as e:
                        # Skip invalid articles
                        continue
                
                return articles
                
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            error_msg = str(e)
            self._log_api_call("GET", endpoint, status_code or 0, duration_ms, error_msg)
            # Return empty list on error rather than failing
            return []
    
    async def search_similar_incidents(
        self,
        description: str,
        limit: int = 5,
    ) -> List[SimilarIncident]:
        """
        Search for similar resolved incidents.
        
        Args:
            description: Incident description to match
            limit: Maximum number of similar incidents
            
        Returns:
            List of similar incidents
        """
        # Extract keywords from description (simple approach)
        keywords = [word for word in description.split() if len(word) > 4][:5]
        
        if not keywords:
            return []
        
        # Build query for resolved incidents with matching keywords
        keyword_query = "^OR".join([f"descriptionLIKE{kw}" for kw in keywords])
        endpoint = "/api/now/table/incident"
        params = {
            "sysparm_query": f"state=6^{keyword_query}",  # state=6 is Resolved
            "sysparm_limit": str(limit),
            "sysparm_fields": "number,short_description,description,state,close_notes",
        }
        
        start_time = time.time()
        error_msg = None
        status_code = 0
        
        try:
            async with httpx.AsyncClient(base_url=self.base_url, auth=self.auth) as client:
                response = await client.get(
                    endpoint,
                    params=params,
                    headers=self.headers,
                    timeout=30.0,
                )
                status_code = response.status_code
                duration_ms = (time.time() - start_time) * 1000
                
                response.raise_for_status()
                data = response.json()
                
                self._log_api_call("GET", endpoint, status_code, duration_ms)
                
                incidents = []
                for item in data.get("result", []):
                    try:
                        incidents.append(SimilarIncident(
                            number=item.get("number", ""),
                            short_description=item.get("short_description", ""),
                            description=item.get("description"),
                            resolution_notes=item.get("close_notes"),
                            state=item.get("state", ""),
                        ))
                    except Exception:
                        continue
                
                return incidents
                
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            error_msg = str(e)
            self._log_api_call("GET", endpoint, status_code or 0, duration_ms, error_msg)
            return []

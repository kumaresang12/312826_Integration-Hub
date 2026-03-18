"""
Session and journey state management for the Journey MCP server.
Thread-safe in-memory storage for journeys, runs, and sessions.
"""

import threading
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional
from schemas import JourneyDefinition, RunStatus, StatusResponse


class SessionManager:
    """Thread-safe manager for journey definitions, runs, and sessions."""
    
    def __init__(self):
        self._lock = threading.RLock()
        # Journey definitions: journeyId -> JourneyDefinition
        self._journeys: Dict[str, JourneyDefinition] = {}
        # Active runs: runId -> run data
        self._runs: Dict[str, Dict] = {}
        # Session tracking: sessionId -> list of runIds
        self._sessions: Dict[str, List[str]] = {}
    
    def create_journey(self, journey_def: JourneyDefinition) -> str:
        """Create a new journey and return its ID."""
        with self._lock:
            journey_id = str(uuid.uuid4())
            self._journeys[journey_id] = journey_def
            return journey_id
    
    def get_journey(self, journey_id: str) -> Optional[JourneyDefinition]:
        """Get a journey definition by ID."""
        with self._lock:
            return self._journeys.get(journey_id)
    
    def create_run(self, journey_id: str, session_id: Optional[str] = None) -> str:
        """Create a new run and return its ID."""
        with self._lock:
            run_id = str(uuid.uuid4())
            journey = self._journeys.get(journey_id)
            if not journey:
                raise ValueError(f"Journey {journey_id} not found")
            
            total_steps = len(journey.steps)
            self._runs[run_id] = {
                "runId": run_id,
                "journeyId": journey_id,
                "status": RunStatus.PENDING,
                "progress": 0.0,
                "currentStep": None,
                "currentStepName": None,
                "completedSteps": 0,
                "totalSteps": total_steps,
                "error": None,
                "startedAt": None,
                "completedAt": None,
                "sessionId": session_id
            }
            
            # Track run in session
            if session_id:
                if session_id not in self._sessions:
                    self._sessions[session_id] = []
                self._sessions[session_id].append(run_id)
            
            return run_id
    
    def get_run(self, run_id: str) -> Optional[Dict]:
        """Get run data by ID."""
        with self._lock:
            return self._runs.get(run_id)
    
    def update_run_status(
        self,
        run_id: str,
        status: RunStatus,
        progress: Optional[float] = None,
        current_step: Optional[str] = None,
        current_step_name: Optional[str] = None,
        completed_steps: Optional[int] = None,
        error: Optional[str] = None
    ) -> None:
        """Update run status and progress."""
        with self._lock:
            if run_id not in self._runs:
                raise ValueError(f"Run {run_id} not found")
            
            run = self._runs[run_id]
            run["status"] = status
            
            if progress is not None:
                run["progress"] = min(100.0, max(0.0, progress))
            
            if current_step is not None:
                run["currentStep"] = current_step
            
            if current_step_name is not None:
                run["currentStepName"] = current_step_name
            
            if completed_steps is not None:
                run["completedSteps"] = completed_steps
            
            if error is not None:
                run["error"] = error
            
            if status == RunStatus.RUNNING and run["startedAt"] is None:
                run["startedAt"] = datetime.now(timezone.utc).isoformat()
            
            if status in (RunStatus.COMPLETED, RunStatus.FAILED):
                run["completedAt"] = datetime.now(timezone.utc).isoformat()
    
    def get_status_response(self, run_id: str) -> Optional[StatusResponse]:
        """Get status response for a run."""
        with self._lock:
            run = self._runs.get(run_id)
            if not run:
                return None
            
            return StatusResponse(
                runId=run["runId"],
                journeyId=run["journeyId"],
                status=run["status"],
                progress=run["progress"],
                currentStep=run["currentStep"],
                currentStepName=run["currentStepName"],
                completedSteps=run["completedSteps"],
                totalSteps=run["totalSteps"],
                error=run["error"],
                startedAt=run["startedAt"],
                completedAt=run["completedAt"]
            )
    
    def get_session_runs(self, session_id: str) -> List[str]:
        """Get all run IDs for a session."""
        with self._lock:
            return self._sessions.get(session_id, []).copy()
    
    def cleanup_old_runs(self, max_age_seconds: int = 3600) -> int:
        """Clean up runs older than max_age_seconds. Returns number of runs cleaned."""
        with self._lock:
            now = datetime.now(timezone.utc)
            to_remove = []
            
            for run_id, run in self._runs.items():
                if run["completedAt"]:
                    completed_at = datetime.fromisoformat(run["completedAt"].replace('Z', '+00:00'))
                    age = (now - completed_at).total_seconds()
                    if age > max_age_seconds:
                        to_remove.append(run_id)
            
            for run_id in to_remove:
                run = self._runs.pop(run_id, None)
                if run and run.get("sessionId"):
                    session_id = run["sessionId"]
                    if session_id in self._sessions:
                        self._sessions[session_id] = [
                            rid for rid in self._sessions[session_id] if rid != run_id
                        ]
            
            return len(to_remove)


# Global session manager instance
session_manager = SessionManager()

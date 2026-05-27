"""Task storage with JSON file persistence."""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import asyncio
from ..models import A2ATask
from ..config import settings


class TaskStore:
    """Persistent task storage using JSON file."""
    
    def __init__(self, storage_path: Optional[str] = None):
        self.storage_path = Path(storage_path or settings.task_storage_path)
        self.tasks: Dict[str, A2ATask] = {}
        self._save_lock = asyncio.Lock()
        self._auto_save_task = None
        self._dirty = False
        
        # Ensure data directory exists
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Load existing tasks
        self.load_all()
    
    def load_all(self):
        """Load all tasks from JSON file."""
        if not self.storage_path.exists():
            return
        
        try:
            with open(self.storage_path, 'r') as f:
                data = json.load(f)
                
            for task_id, task_data in data.items():
                try:
                    # Parse datetime fields
                    task = A2ATask(**task_data)
                    self.tasks[task_id] = task
                except Exception as e:
                    print(f"Error loading task {task_id}: {e}")
                    continue
                    
        except Exception as e:
            print(f"Error loading tasks from {self.storage_path}: {e}")
    
    async def save_all(self):
        """Save all tasks to JSON file."""
        async with self._save_lock:
            try:
                # Convert tasks to dict
                data = {}
                for task_id, task in self.tasks.items():
                    data[task_id] = json.loads(task.model_dump_json())
                
                # Write to temp file first, then rename (atomic operation)
                temp_path = self.storage_path.with_suffix('.tmp')
                with open(temp_path, 'w') as f:
                    json.dump(data, f, indent=2, default=str)
                
                # Atomic rename
                temp_path.replace(self.storage_path)
                self._dirty = False
                
            except Exception as e:
                print(f"Error saving tasks to {self.storage_path}: {e}")
    
    def save_task(self, task: A2ATask):
        """Save or update a task."""
        self.tasks[task.id] = task
        self._dirty = True
    
    def load_task(self, task_id: str) -> Optional[A2ATask]:
        """Load a task by ID."""
        return self.tasks.get(task_id)
    
    def list_tasks(self) -> List[A2ATask]:
        """List all tasks."""
        return list(self.tasks.values())
    
    def delete_task(self, task_id: str):
        """Delete a task."""
        if task_id in self.tasks:
            del self.tasks[task_id]
            self._dirty = True
    
    async def auto_save_loop(self):
        """Background task to auto-save every 2 seconds if dirty."""
        while True:
            await asyncio.sleep(2)
            if self._dirty:
                await self.save_all()
    
    def start_auto_save(self):
        """Start auto-save background task."""
        if self._auto_save_task is None:
            self._auto_save_task = asyncio.create_task(self.auto_save_loop())
    
    async def stop_auto_save(self):
        """Stop auto-save and perform final save."""
        if self._auto_save_task:
            self._auto_save_task.cancel()
            try:
                await self._auto_save_task
            except asyncio.CancelledError:
                pass
        
        # Final save
        if self._dirty:
            await self.save_all()


# Global task store instance
task_store = TaskStore()

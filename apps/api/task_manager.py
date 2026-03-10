
import asyncio
import uuid
from typing import Dict, Optional

class TaskManager:
    def __init__(self):
        self._cancellation_events: Dict[str, asyncio.Event] = {}
        self._active_executions: Dict[str, str] = {}

    def start_project(self, project_id: str) -> str:
        """
        Registers a new execution for a project. Returns a unique execution_id.
        """
        execution_id = str(uuid.uuid4())
        self._active_executions[project_id] = execution_id
        
        # Ensure we have a cancellation event for this project
        if project_id in self._cancellation_events:
            self._cancellation_events[project_id].clear()
        else:
            self._cancellation_events[project_id] = asyncio.Event()
            
        return execution_id

    def finish_project(self, project_id: str, execution_id: str):
        if self._active_executions.get(project_id) == execution_id:
            del self._active_executions[project_id]
            if project_id in self._cancellation_events:
                del self._cancellation_events[project_id]

    def cancel_project(self, project_id: str) -> bool:
        """
        Signals all executions for a project to stop.
        """
        if project_id in self._cancellation_events:
            self._cancellation_events[project_id].set()
            return True
        return False

    def is_cancelled(self, project_id: str) -> bool:
        if project_id in self._cancellation_events:
            return self._cancellation_events[project_id].is_set()
        return False

    def is_running(self, project_id: str) -> bool:
        return project_id in self._active_executions

task_manager = TaskManager()


from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from apps.api.task_manager import task_manager

router = APIRouter()

class StopRequest(BaseModel):
    project_id: str

@router.post("/")
async def stop_project(request: StopRequest):
    """
    Terminates an ongoing project process.
    """
    success = task_manager.cancel_project(request.project_id)
    if success:
        return {"status": "success", "message": f"Project {request.project_id} stop signal sent."}
    else:
        return {"status": "ignored", "message": f"Project {request.project_id} is not running or already stopped."}

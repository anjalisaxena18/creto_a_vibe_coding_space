from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from apps.api.workflow_runner import stream_generator_wrapper
from apps.api.deps import verify_django_token
import uuid

router = APIRouter()

class ActionRequest(BaseModel):
    query: str
    project_id: str | None = None
    files: list[str] = []
    mcp_config: dict | None = None
    user_email: str | None = None

@router.post("/")
async def analyze_action(request: ActionRequest, user_info: dict = Depends(verify_django_token)):
    """
    Analyzes user intent and executes the recommended workflow in a single step.
    Consolidates intent analysis and execution into one streaming response.
    """
    # Use email from authenticated user info if available, otherwise from request
    email = user_info.get("email") if isinstance(user_info, dict) else request.user_email
    
    try:
        return StreamingResponse(
            stream_generator_wrapper(
                intent=request.query,
                project_id=request.project_id,
                mcp_config=request.mcp_config,
                user_email=email,
                entry_point="router"
            ),
            media_type="application/x-ndjson",
            headers={
                "X-Accel-Buffering": "no",
                "Cache-Control": "no-cache",
                "Connection": "keep-alive"
            }
        )
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

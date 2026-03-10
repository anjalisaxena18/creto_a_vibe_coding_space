import sys
import asyncio

if sys.platform == "win32":
    import selectors

    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    try:
        _current_loop = asyncio.get_event_loop()
        if isinstance(_current_loop, asyncio.ProactorEventLoop):
            print("[WINDOWS FIX] Replacing ProactorEventLoop with SelectorEventLoop")
            _selector = selectors.SelectSelector()
            _new_loop = asyncio.SelectorEventLoop(_selector)
            asyncio.set_event_loop(_new_loop)
    except RuntimeError:
        pass  # No event loop yet — policy will handle it

    print("[WINDOWS FIX] Event loop policy set to WindowsSelectorEventLoopPolicy")

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

import uvicorn
import os
import mimetypes

if os.getenv("LANGSMITH_API_KEY"):
    try:
        from langsmith import Client  # safe import
        client = Client()
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_PROJECT"] = "vibe-langgraph-platform"
        print("[OK] LangSmith tracing enabled")
    except Exception as e:
        print(f"[WARNING] LangSmith init failed: {e}")
else:
    print("[WARNING] LANGSMITH_API_KEY not set. Tracing disabled.")

app = FastAPI(title="Vibe LangGraph API", version="3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from apps.api.routes import generate, edit, validate, report, action, chat, debug, stop
from apps.api.deps import verify_django_token, get_project_store
from fastapi import Depends

# @app.get("/api/v1/projects", dependencies=[Depends(verify_django_token)])
# async def get_projects():
#     store = get_project_store()
#     projects = await store.get_history()
#     return [p.model_dump() for p in projects]

from pydantic import BaseModel
from typing import List

class ProjectRequest(BaseModel):
    id: List[str]

@app.post("/api/v1/projects")
async def get_projects(request: ProjectRequest):
    from apps.api.deps import get_project_store

    print("Received IDs from body:", request.id)

    store = get_project_store()

    all_projects = await store.get_history()
    projects = [p for p in all_projects if str(p.id) in request.id]

    return [p.model_dump() for p in projects]

@app.get("/api/v1/projects/{project_id}/files")
async def get_project_files(project_id: str):
    try:
        from apps.api.deps import get_project_store
        store = get_project_store()
        data = await store.get_latest(project_id)
        files = data.get("files", {}) if data else {}
        return {"project_id": project_id, "files": files, "count": len(files)}
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500, detail=f"Failed to load project files: {str(e)}"
        )

@app.get("/api/v1/projects/{project_id}/messages", dependencies=[Depends(verify_django_token)])
async def get_project_messages(project_id: str):
    store = get_project_store()
    messages = await store.get_chat_messages(project_id)

    return [
        {
            "id": m.id,
            "role": m.role,
            "content": m.content,
            "created_at": str(m.created_at),
        }
        for m in messages
    ]

app.include_router(action.router, prefix="/api/v1/action", tags=["action"], dependencies=[Depends(verify_django_token)])
app.include_router(chat.router, prefix="/api/v1/chat", tags=["chat"], dependencies=[Depends(verify_django_token)])
app.include_router(generate.router, prefix="/api/v1/generate", tags=["generate"], dependencies=[Depends(verify_django_token)])
app.include_router(edit.router, prefix="/api/v1/edit", tags=["edit"], dependencies=[Depends(verify_django_token)])
app.include_router(debug.router, prefix="/api/v1/debug", tags=["debug"], dependencies=[Depends(verify_django_token)])
app.include_router(validate.router, prefix="/api/v1/validate", tags=["validate"], dependencies=[Depends(verify_django_token)])
app.include_router(report.router, prefix="/api/v1/projects", tags=["report"], dependencies=[Depends(verify_django_token)])
app.include_router(stop.router, prefix="/api/v1/stop", tags=["stop"], dependencies=[Depends(verify_django_token)])

mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("application/javascript", ".jsx")

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
PROJECTS_DIR = os.path.join(FRONTEND_DIR, "p")

os.makedirs(FRONTEND_DIR, exist_ok=True)
os.makedirs(PROJECTS_DIR, exist_ok=True)

app.mount("/static", StaticFiles(directory=FRONTEND_DIR, html=True), name="static")


@app.get("/")
async def root():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

from utils.db import init_db, init_checkpointer


@app.on_event("startup")
async def on_startup():
    try:
        await init_db()
        print("[STARTUP] Database tables verified.")
    except Exception as e:
        print(f"[STARTUP] DB init failed (non-fatal): {e}")

    try:
        # init_checkpointer must lazy-import PostgresSaver inside
        await init_checkpointer()
        print("[STARTUP] Checkpoint tables verified.")
    except Exception as e:
        print(f"[STARTUP] Checkpointer init failed (non-fatal): {e}")

if __name__ == "__main__":
    import selectors

    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")

    config = uvicorn.Config(
        "apps.api.main:app",
        host=host,
        port=port,
        log_level="info",
        reload=False,
        loop="asyncio",
    )
    server = uvicorn.Server(config)

    if sys.platform == "win32":
        def _selector_loop_factory():
            return asyncio.SelectorEventLoop(selectors.SelectSelector())

        print(f"[STARTUP] Windows detected — using SelectorEventLoop (port {port})")
        asyncio.run(server.serve(), loop_factory=_selector_loop_factory)
    else:
        asyncio.run(server.serve())
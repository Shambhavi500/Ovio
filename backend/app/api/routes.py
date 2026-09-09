"""
OVIO API Routes: REST and WebSocket endpoints.
"""
import os
import asyncio
import json
from pathlib import Path
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect, UploadFile, File
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

from app.core.schemas import (
    CreateProjectRequest, RenameProjectRequest, StartWorkflowRequest, AnalyzeMediaRequest,
    AgentResponse, WorkflowUpdate,
)
from app.integrations.davinci import capabilities as davinci_caps
from app.integrations.davinci.connection import test_connection, reset_connection
from app.integrations.parallel.client import parallel_client
from app.agents.research_agent import ParallelResearchAgent
from app.integrations.google_cloud.agent_builder import google_cloud_agent_builder
from app.services import project_service, media_service, workflow_service

router = APIRouter(prefix="/api")


# -- Health --------------------------------------------------------------------

@router.get("/health")
def health_check():
    return {"status": "ok", "service": "OVIO API"}


# -- Projects ------------------------------------------------------------------

@router.post("/projects")
def create_project(req: CreateProjectRequest):
    try:
        project = project_service.create_project(req.name)
        return {"success": True, "project": project.model_dump()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/projects")
def list_projects():
    try:
        projects = project_service.list_projects()
        return {"projects": [p.model_dump() for p in projects]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/projects/{project_id}")
def get_project(project_id: str):
    try:
        project = project_service.get_project(project_id)
        return project.model_dump()
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/projects/{project_id}/rename")
def rename_project(project_id: str, req: RenameProjectRequest):
    try:
        project = project_service.rename_project(project_id, req.name)
        return {"success": True, "project": project.model_dump()}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/projects/{project_id}")
def delete_project(project_id: str):
    try:
        project_service.delete_project(project_id)
        return {"success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# -- Media ---------------------------------------------------------------------

@router.post("/projects/{project_id}/media/upload")
async def upload_media(project_id: str, files: List[UploadFile] = File(...)):
    """Upload media files (Photos or Videos) for a project and extract metadata."""
    try:
        project = project_service.get_project(project_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")

    uploaded_media = []
    for file in files:
        try:
            content = await file.read()
            saved_path = project_service.save_uploaded_media(project_id, file.filename, content)
            mf = media_service.inspect_file(str(saved_path))
            uploaded_media.append(mf)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Failed to process '{file.filename}': {e}")

    existing_paths = {m.path: m for m in project.media_files}
    for m in uploaded_media:
        existing_paths[m.path] = m
    all_media = list(existing_paths.values())
    project_service.update_media(project_id, all_media)

    return {
        "success": True,
        "uploaded_count": len(uploaded_media),
        "media": [m.model_dump() for m in all_media],
    }


@router.get("/media/file")
def get_media_file(path: str):
    """Serve a local media file or image thumbnail for preview."""
    try:
        from app.core.security import validate_path
        safe_path = validate_path(path)
        return FileResponse(str(safe_path))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/media/analyze")
def analyze_media(req: AnalyzeMediaRequest):
    try:
        media_files = media_service.inspect_files(req.file_paths)
        project_service.update_media(req.project_id, media_files)
        return {
            "success": True,
            "media": [mf.model_dump() for mf in media_files],
            "count": len(media_files),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# -- Partner Integration: Parallel ---------------------------------------------

class ParallelResearchRequest(BaseModel):
    query: str = Field(description="Search topic, platform, or editorial question")
    platform: Optional[str] = Field(None, description="Optional target platform identifier")


@router.get("/parallel/status")
def get_parallel_status():
    """Return diagnostic status and readiness of the Parallel partner integration."""
    return parallel_client.get_status()


@router.post("/parallel/research")
def execute_parallel_research(req: ParallelResearchRequest):
    """Execute grounded media research via Parallel Search API or verified standards."""
    try:
        agent = ParallelResearchAgent()
        result = agent.research(req.query)
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# -- Google Cloud Integration --------------------------------------------------

class CloudBackupRequest(BaseModel):
    file_path: str = Field(description="Local path of media or render file to backup")


@router.get("/gcp/status")
def get_gcp_status():
    """Return status of Google Cloud Agent Platform, Vertex AI, and Cloud Storage."""
    return google_cloud_agent_builder.get_status()


@router.post("/gcp/backup")
def execute_cloud_backup(req: CloudBackupRequest):
    """Demonstrate or execute cloud asset backup to Google Cloud Storage."""
    try:
        result = google_cloud_agent_builder.backup_render(req.file_path)
        return {"success": True, "backup": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# -- Workflow ------------------------------------------------------------------

@router.post("/workflow/start")
async def start_workflow(req: StartWorkflowRequest):
    """Start a workflow. Returns workflow_id immediately; use WebSocket for streaming updates."""
    try:
        try:
            project_service.get_project(req.project_id)
        except FileNotFoundError:
            raise HTTPException(status_code=404, detail=f"Project '{req.project_id}' not found.")

        import uuid
        workflow_id = str(uuid.uuid4())

        async def _run():
            await workflow_service.run_workflow(
                project_id=req.project_id,
                user_request=req.user_request,
                media_file_paths=req.media_file_paths,
            )

        asyncio.create_task(_run())
        return {"success": True, "workflow_id": workflow_id, "message": "Workflow started."}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/workflow/{workflow_id}/status")
def get_workflow_status(workflow_id: str):
    """Poll workflow status."""
    state = workflow_service.get_workflow(workflow_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found.")
    return state.model_dump()


# -- WebSocket: streaming workflow ---------------------------------------------

@router.websocket("/ws/workflow")
async def ws_workflow(websocket: WebSocket):
    """
    WebSocket endpoint for real-time workflow streaming.
    Client sends: {"project_id": ..., "user_request": ..., "media_file_paths": [...]}
    Server streams: WorkflowUpdate JSON objects.
    """
    await websocket.accept()
    try:
        raw = await websocket.receive_text()
        req_data = json.loads(raw)

        project_id = req_data.get("project_id", "")
        user_request = req_data.get("user_request", "")
        media_file_paths = req_data.get("media_file_paths", [])

        if not project_id or not user_request:
            await websocket.send_text(json.dumps({
                "error": "project_id and user_request are required."
            }))
            await websocket.close()
            return

        async def send_update(update: WorkflowUpdate):
            try:
                await websocket.send_text(update.model_dump_json())
            except Exception:
                pass

        final_state = await workflow_service.run_workflow(
            project_id=project_id,
            user_request=user_request,
            media_file_paths=media_file_paths,
            on_update=send_update,
        )

        await websocket.send_text(json.dumps({
            "type": "final_state",
            "workflow_id": final_state.id,
            "stage": final_state.stage,
            "error": final_state.error,
            "render_output_path": final_state.render_output_path,
        }))

    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await websocket.send_text(json.dumps({"error": str(e)}))
        except Exception:
            pass
    finally:
        try:
            await websocket.close()
        except Exception:
            pass


# -- DaVinci Resolve -----------------------------------------------------------

@router.get("/davinci/capabilities")
def get_davinci_capabilities():
    caps = davinci_caps.resolve_capabilities()
    return caps.model_dump()


@router.post("/davinci/connect")
def connect_davinci():
    reset_connection()
    success, message = test_connection()
    if success:
        caps = davinci_caps.resolve_capabilities()
        return {"success": True, "message": message, "capabilities": caps.model_dump()}
    return {"success": False, "message": message}


@router.post("/davinci/reset")
def reset_davinci():
    reset_connection()
    return {"success": True, "message": "Connection reset. Will reconnect on next operation."}

from pydantic import BaseModel, Field
from typing import List, Optional, Any, Dict, Union
from datetime import datetime
from enum import Enum


# ─── Enums ──────────────────────────────────────────────────────────────────

class WorkflowStage(str, Enum):
    IDLE = "idle"
    UNDERSTANDING = "understanding"
    ANALYZING = "analyzing"
    PLANNING = "planning"
    VALIDATING_PLAN = "validating_plan"
    CONNECTING = "connecting"
    CONNECTING_RESOLVE = "connecting_resolve"
    EXECUTING = "executing"
    VALIDATING_RESULT = "validating_result"
    DIAGNOSING = "diagnosing"
    CORRECTING = "correcting"
    RETRYING = "retrying"
    RENDERING = "rendering"
    VERIFYING_OUTPUT = "verifying_output"
    COMPLETE = "complete"
    SUCCESS = "success"
    FAILED = "failed"
    BLOCKED = "blocked"
    BLOCKED_EXTERNAL = "blocked_external"
    UNSUPPORTED = "unsupported"
    CANCELLED = "cancelled"

class ExecutionStatus(str, Enum):
    SUCCESS = "success"
    PARTIAL_SUCCESS = "partial_success"
    FAILED = "failed"
    BLOCKED_EXTERNAL = "blocked_external"
    UNSUPPORTED = "unsupported"

class OperationStatus(str, Enum):
    SUCCESS = "success"
    FAILURE = "failure"
    SKIPPED = "skipped"
    PENDING = "pending"


# ─── Core Edit DSL ──────────────────────────────────────────────────────────

class EditOperation(BaseModel):
    operation: str = Field(description="Name of the operation (e.g., trim_clip, add_subtitles)")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Parameters for the operation")

class EditPlan(BaseModel):
    goal: str = Field(description="The natural language goal of this edit plan")
    target_duration: Optional[float] = Field(None, description="Target duration in seconds")
    aspect_ratio: Optional[str] = Field(None, description="Target aspect ratio, e.g., '9:16'")
    platform: Optional[str] = Field(None, description="Target platform, e.g., 'instagram_reel'")
    operations: List[EditOperation] = Field(description="Ordered list of deterministic operations")
    validation_requirements: List[str] = Field(default_factory=list, description="Criteria the final render must meet")


# ─── Operation Results ───────────────────────────────────────────────────────

class OperationResult(BaseModel):
    success: bool
    operation: str
    duration_ms: int = 0
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    error_code: Optional[str] = None
    message: Optional[str] = None
    recoverable: bool = True
    details: Optional[Dict[str, Any]] = None
    retry_count: int = 0


# ─── Media ──────────────────────────────────────────────────────────────────

class MediaFile(BaseModel):
    id: str
    filename: str
    path: str  # Path is always validated against allowed roots - never raw user input
    duration: Optional[float] = None
    resolution: Optional[str] = None
    fps: Optional[float] = None
    codec: Optional[str] = None
    audio: Optional[bool] = None
    size_bytes: Optional[int] = None
    analysis: Optional[Dict[str, Any]] = None  # Gemini analysis results

class MediaAnalysis(BaseModel):
    file_id: str
    scene_type: Optional[str] = None
    shot_type: Optional[str] = None
    camera_motion: Optional[str] = None
    has_dialogue: bool = False
    dialogue_transcript: Optional[str] = None
    important_moments: List[Dict[str, Any]] = Field(default_factory=list)
    quality_score: Optional[float] = None
    notes: Optional[str] = None


# ─── Projects ────────────────────────────────────────────────────────────────

class Project(BaseModel):
    id: str
    name: str
    created_at: str
    updated_at: str
    media_files: List[MediaFile] = Field(default_factory=list)
    edit_plans: List[EditPlan] = Field(default_factory=list)
    workflow_history: List[str] = Field(default_factory=list)  # workflow IDs


# ─── Workflow ─────────────────────────────────────────────────────────────────

class ExecutionLogEntry(BaseModel):
    id: str
    timestamp: str
    agent: str
    operation: str
    status: str  # "started" | "success" | "failure" | "skipped"
    duration_ms: int = 0
    retry_count: int = 0
    error_code: Optional[str] = None
    details: Optional[Dict[str, Any]] = None

class WorkflowState(BaseModel):
    id: str
    project_id: str
    user_request: str
    stage: WorkflowStage = WorkflowStage.IDLE
    edit_plan: Optional[EditPlan] = None
    plan_validation_passed: Optional[bool] = None
    plan_validation_errors: List[str] = Field(default_factory=list)
    execution_results: List[OperationResult] = Field(default_factory=list)
    qa_result: Optional[Dict[str, Any]] = None
    correction_count: int = 0
    render_output_path: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    error: Optional[str] = None
    log: List[ExecutionLogEntry] = Field(default_factory=list)

class WorkflowUpdate(BaseModel):
    """Sent over WebSocket to frontend."""
    workflow_id: str
    stage: WorkflowStage
    message: str
    log_entry: Optional[ExecutionLogEntry] = None
    edit_plan: Optional[EditPlan] = None
    qa_result: Optional[Dict[str, Any]] = None
    render_output_path: Optional[str] = None
    error: Optional[str] = None
    progress_pct: int = 0  # 0-100


# ─── QA ──────────────────────────────────────────────────────────────────────

class QAResult(BaseModel):
    passed: bool
    quality_score: float  # 0.0 - 1.0
    failures: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    execution_status: Optional[ExecutionStatus] = None
    execution_failure: bool = False
    details: Optional[Dict[str, Any]] = None


# ─── Resolve ─────────────────────────────────────────────────────────────────

class ResolveCapabilities(BaseModel):
    connected: bool
    version: Optional[str] = None
    process_running: bool = False
    worker_running: bool = False
    project_management: bool = False
    media_import: bool = False
    timeline_creation: bool = False
    clip_operations: bool = False
    subtitle_operations: bool = False
    audio_operations: bool = False
    render: bool = False
    error: Optional[str] = None


# ─── API Responses ──────────────────────────────────────────────────────────

class AgentResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None

class StartWorkflowRequest(BaseModel):
    project_id: str
    user_request: str
    media_file_paths: List[str] = Field(default_factory=list)

class CreateProjectRequest(BaseModel):
    name: str

class RenameProjectRequest(BaseModel):
    name: str

class AnalyzeMediaRequest(BaseModel):
    project_id: str
    file_paths: List[str]


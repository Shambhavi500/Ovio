// OVIO TypeScript types — mirrors backend schemas

export type WorkflowStage =
  | "idle"
  | "understanding"
  | "analyzing"
  | "planning"
  | "validating_plan"
  | "connecting"
  | "executing"
  | "validating_result"
  | "diagnosing"
  | "correcting"
  | "retrying"
  | "rendering"
  | "complete"
  | "failed";

export interface EditOperation {
  operation: string;
  parameters: Record<string, unknown>;
}

export interface EditPlan {
  goal: string;
  target_duration?: number;
  aspect_ratio?: string;
  platform?: string;
  operations: EditOperation[];
  validation_requirements: string[];
}

export interface OperationResult {
  success: boolean;
  operation: string;
  duration_ms: number;
  result?: Record<string, unknown>;
  error?: string;
  error_code?: string;
  message?: string;
  recoverable: boolean;
  retry_count: number;
}

export interface MediaFile {
  id: string;
  filename: string;
  path: string;
  duration?: number;
  resolution?: string;
  fps?: number;
  codec?: string;
  audio?: boolean;
  size_bytes?: number;
  analysis?: Record<string, unknown>;
}

export interface ExecutionLogEntry {
  id: string;
  timestamp: string;
  agent: string;
  operation: string;
  status: "started" | "success" | "failure" | "skipped";
  duration_ms: number;
  retry_count: number;
  error_code?: string;
  details?: Record<string, unknown>;
}

export interface WorkflowUpdate {
  workflow_id: string;
  stage: WorkflowStage;
  message: string;
  log_entry?: ExecutionLogEntry;
  edit_plan?: EditPlan;
  qa_result?: QAResult;
  render_output_path?: string;
  error?: string;
  progress_pct: number;
}

export interface QAResult {
  passed: boolean;
  quality_score: number;
  failures: string[];
  recommendations: string[];
  details?: Record<string, unknown>;
}

export interface ResolveCapabilities {
  connected: boolean;
  version?: string;
  process_running?: boolean;
  worker_running?: boolean;
  project_management: boolean;
  media_import: boolean;
  timeline_creation: boolean;
  clip_operations: boolean;
  subtitle_operations: boolean;
  audio_operations: boolean;
  render: boolean;
  error?: string;
}

export interface Project {
  id: string;
  name: string;
  created_at: string;
  updated_at: string;
  media_files: MediaFile[];
  edit_plans: EditPlan[];
  workflow_history: string[];
}

export interface WorkflowState {
  id: string;
  project_id: string;
  user_request: string;
  stage: WorkflowStage;
  edit_plan?: EditPlan;
  plan_validation_passed?: boolean;
  plan_validation_errors: string[];
  execution_results: OperationResult[];
  qa_result?: QAResult;
  correction_count: number;
  render_output_path?: string;
  started_at?: string;
  completed_at?: string;
  error?: string;
  log: ExecutionLogEntry[];
}

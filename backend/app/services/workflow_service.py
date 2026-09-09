"""
OVIO Workflow Service.
Orchestrates the full AI editing pipeline:
  Understanding -> Analyzing -> Parallel Research -> Planning -> Validating -> Executing -> QA -> Correcting -> Rendering -> Complete
Streams WorkflowUpdate events via async callback.
"""
import os
import uuid
import asyncio
from datetime import datetime, timezone
from typing import Callable, Awaitable, Optional
from pathlib import Path

from app.core.schemas import (
    WorkflowState, WorkflowStage, WorkflowUpdate,
    EditPlan, ExecutionLogEntry, OperationResult,
)
from app.core.logger import OperationLogger
from app.core.config import config
from app.agents.planner import EditPlannerAgent
from app.agents.media_analyst import MediaAnalystAgent
from app.agents.research_agent import ParallelResearchAgent
from app.agents.validator import PlanValidatorAgent
from app.agents.qa_critic import QACriticAgent
from app.agents.correction_agent import CorrectionAgent
from app.integrations.google_cloud.agent_builder import google_cloud_agent_builder
from app.services.execution_engine import ExecutionEngine
from app.services.media_service import inspect_files
from app.services import project_service


# Type alias for the update callback (async)
UpdateCallback = Callable[[WorkflowUpdate], Awaitable[None]]

# In-memory store of active workflows
_workflows: dict[str, WorkflowState] = {}


def get_workflow(workflow_id: str) -> Optional[WorkflowState]:
    return _workflows.get(workflow_id)


async def run_workflow(
    project_id: str,
    user_request: str,
    media_file_paths: list[str],
    on_update: Optional[UpdateCallback] = None,
) -> WorkflowState:
    """
    Run the full OVIO editing workflow.
    Calls on_update after every significant state change.
    Returns the final WorkflowState.
    """

    workflow_id = str(uuid.uuid4())
    op_logger = OperationLogger()

    state = WorkflowState(
        id=workflow_id,
        project_id=project_id,
        user_request=user_request,
        stage=WorkflowStage.IDLE,
        started_at=datetime.now(timezone.utc).isoformat(),
    )
    _workflows[workflow_id] = state

    async def emit(stage: WorkflowStage, message: str, progress: int = 0, **kwargs):
        state.stage = stage
        update = WorkflowUpdate(
            workflow_id=workflow_id,
            stage=stage,
            message=message,
            progress_pct=progress,
            **kwargs,
        )
        if on_update:
            try:
                await on_update(update)
            except Exception:
                pass

    def add_log(agent: str, operation: str, status: str, error_code: str = None) -> ExecutionLogEntry:
        entry = ExecutionLogEntry(
            id=str(uuid.uuid4()),
            timestamp=datetime.now(timezone.utc).isoformat(),
            agent=agent,
            operation=operation,
            status=status,
            error_code=error_code,
        )
        state.log.append(entry)
        return entry

    try:
        # -- STAGE 1: UNDERSTANDING --------------------------------------------
        await emit(WorkflowStage.UNDERSTANDING, "Understanding your request...", 5)
        add_log("Director", "understand_request", "success")
        await asyncio.sleep(0.5)

        # -- STAGE 2: ANALYZING MEDIA & PARALLEL RESEARCH ----------------------
        await emit(WorkflowStage.ANALYZING, f"Analyzing {len(media_file_paths)} media files...", 15)
        media_files = []
        if media_file_paths:
            media_files = inspect_files(media_file_paths)
            analyst = MediaAnalystAgent(op_logger)
            for mf in media_files:
                add_log("MediaAnalyst", f"analyze:{mf.filename}", "started")
                try:
                    analysis = analyst.analyze_file(mf)
                    mf.analysis = analysis.model_dump()
                    add_log("MediaAnalyst", f"analyze:{mf.filename}", "success")
                except Exception:
                    add_log("MediaAnalyst", f"analyze:{mf.filename}", "failure", "ANALYSIS_FAILED")

            try:
                project_service.update_media(project_id, media_files)
            except Exception:
                pass

        media_summary = [{"filename": mf.filename, "path": mf.path, "duration": mf.duration} for mf in media_files]
        await emit(WorkflowStage.ANALYZING, f"Analyzed {len(media_files)} clips", 25)

        # Partner Integration: Parallel Research Agent
        await emit(WorkflowStage.ANALYZING, "Querying Parallel Search for video delivery specifications...", 28)
        add_log("ParallelResearcher", "parallel_search", "started")
        researcher = ParallelResearchAgent(op_logger)
        research_result = researcher.research(user_request)
        research_context = research_result.get("research_context", "")
        research_source = (research_result.get("raw_result") or {}).get("source", "parallel")
        add_log("ParallelResearcher", f"parallel_search:{research_source}", "success")
        await emit(WorkflowStage.ANALYZING, f"Parallel intelligence grounded: {research_source}", 32)

        # -- STAGE 3: PLANNING -------------------------------------------------
        await emit(WorkflowStage.PLANNING, "Generating edit plan with Gemini Enterprise...", 35)
        add_log("EditPlanner", "plan_generation", "started")

        output_dir = str(Path(config.OVIO_PROJECT_ROOT) / project_id / "renders")
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        try:
            planner = EditPlannerAgent(op_logger)
            plan = planner.plan(
                user_request=user_request,
                available_media=media_summary,
                research_context=research_context,
                project_id=project_id,
                output_dir=output_dir,
            )
            state.edit_plan = plan
            add_log("EditPlanner", "plan_generation", "success")
            await emit(WorkflowStage.PLANNING, f"Edit plan ready: {len(plan.operations)} operations", 40,
                       edit_plan=plan)

            try:
                project_service.add_edit_plan(project_id, plan)
            except Exception:
                pass

        except Exception as e:
            add_log("EditPlanner", "plan_generation", "failure", "PLAN_GENERATION_FAILED")
            state.error = str(e)
            await emit(WorkflowStage.FAILED, f"Edit planning failed: {e}", 40)
            state.stage = WorkflowStage.FAILED
            state.completed_at = datetime.now(timezone.utc).isoformat()
            return state

        # -- STAGE 4: VALIDATING PLAN ------------------------------------------
        await emit(WorkflowStage.VALIDATING_PLAN, "Validating edit plan...", 45)
        add_log("PlanValidator", "validate_plan", "started")

        validator = PlanValidatorAgent(op_logger)
        passed, errors = validator.validate(plan, media_file_paths)
        state.plan_validation_passed = passed
        state.plan_validation_errors = errors

        if not passed:
            add_log("PlanValidator", "validate_plan", "failure", "VALIDATION_FAILED")
            await emit(WorkflowStage.FAILED,
                f"Plan validation failed: {'; '.join(errors[:3])}", 45)
            state.stage = WorkflowStage.FAILED
            state.completed_at = datetime.now(timezone.utc).isoformat()
            return state

        add_log("PlanValidator", "validate_plan", "success")
        await emit(WorkflowStage.VALIDATING_PLAN, "Plan validated successfully", 50)

        # -- STAGE 5: CONNECTING + EXECUTING -----------------------------------
        await emit(WorkflowStage.CONNECTING_RESOLVE, "Connecting to DaVinci Resolve...", 52)
        add_log("ResolveExecutor", "connect", "started")

        engine = ExecutionEngine(op_logger)
        execution_results: list[OperationResult] = []

        async def on_op_progress(current: int, total: int, result: OperationResult):
            status = "success" if result.success else "failure"
            entry = add_log("ResolveExecutor", result.operation, status,
                           error_code=result.error_code)
            pct = 52 + int((current / total) * 30)
            await emit(WorkflowStage.EXECUTING,
                f"[{current}/{total}] {result.operation}: {'OK' if result.success else result.error_code}",
                pct, log_entry=entry)

        loop = asyncio.get_event_loop()

        def _run_sync():
            return engine.execute_plan(
                plan,
                progress_callback=lambda c, t, r: asyncio.run_coroutine_threadsafe(
                    on_op_progress(c, t, r), loop
                ).result(),
            )

        execution_results = await loop.run_in_executor(None, _run_sync)
        state.execution_results = execution_results

        summary = ExecutionEngine.summarize(execution_results)
        await emit(WorkflowStage.EXECUTING,
            f"Execution complete: {summary['succeeded']}/{summary['total']} operations succeeded", 82)

        # Check for infrastructure/connection failures
        conn_failure = any(
            r.error_code == "RESOLVE_NOT_CONNECTED" or (not r.success and "RESOLVE_NOT_CONNECTED" in (r.error or ""))
            for r in execution_results
        )
        if conn_failure:
            state.stage = WorkflowStage.BLOCKED_EXTERNAL
            state.error = (
                "DaVinci Resolve connection blocked: external IPC is restricted (Free edition) or worker offline. "
                "In DaVinci Resolve, run 'Workspace > Scripts > Utility > ovio_worker' to connect via OVIO Worker."
            )
            state.completed_at = datetime.now(timezone.utc).isoformat()
            qa_blocked = {
                "passed": False,
                "quality_score": 0.0,
                "execution_failure": True,
                "execution_status": "blocked_external",
                "failures": [
                    "DaVinci Resolve external scripting IPC is restricted or worker is offline on port 7799."
                ],
                "recommendations": [
                    "In DaVinci Resolve, run 'Workspace > Scripts > Utility > ovio_worker' to connect via OVIO Worker."
                ],
            }
            state.qa_result = qa_blocked
            add_log("ResolveExecutor", "execute_plan", "failure", "RESOLVE_NOT_CONNECTED")
            await emit(WorkflowStage.BLOCKED_EXTERNAL,
                "Workflow blocked: DaVinci Resolve is not connected. In DaVinci Resolve, run 'Workspace > Scripts > Utility > ovio_worker'",
                100, qa_result=qa_blocked, error=state.error)
            op_logger.save(workflow_id)
            return state

        # -- STAGE 6: QA -------------------------------------------------------
        await emit(WorkflowStage.VALIDATING_RESULT, "Evaluating result quality...", 85)
        add_log("QACritic", "evaluate", "started")

        render_result = next((r for r in execution_results if r.operation == "render_video" and r.success), None)
        render_path = (render_result.result or {}).get("output_path") if render_result else None

        qa_critic = QACriticAgent(op_logger)
        qa_result = await loop.run_in_executor(
            None, lambda: qa_critic.evaluate(user_request, plan, execution_results, render_path)
        )
        state.qa_result = qa_result.model_dump()
        add_log("QACritic", "evaluate", "success" if qa_result.passed else "failure")

        await emit(WorkflowStage.VALIDATING_RESULT,
            f"QA score: {qa_result.quality_score:.0%} - {'Passed' if qa_result.passed else 'Issues found'}",
            87, qa_result=qa_result.model_dump())

        # -- STAGE 7: CORRECTION LOOP ------------------------------------------
        correction_count = 0
        max_retries = config.MAX_CORRECTION_RETRIES

        while not qa_result.passed and correction_count < max_retries:
            correction_count += 1
            state.correction_count = correction_count

            await emit(WorkflowStage.DIAGNOSING,
                f"Diagnosing failures (attempt {correction_count}/{max_retries})...", 88)
            add_log("CorrectionAgent", f"correct_attempt_{correction_count}", "started")

            failed_results = [r for r in execution_results if not r.success]
            corrector = CorrectionAgent(op_logger)
            corrected_plan = await loop.run_in_executor(
                None, lambda: corrector.correct(user_request, plan, qa_result, failed_results, correction_count)
            )

            await emit(WorkflowStage.CORRECTING,
                f"Applying corrections ({len(corrected_plan.operations)} operations)...", 89)
            add_log("CorrectionAgent", f"correct_attempt_{correction_count}", "success")

            await emit(WorkflowStage.RETRYING, "Retrying with corrected plan...", 90)

            passed2, errors2 = validator.validate(corrected_plan, media_file_paths)
            if not passed2:
                add_log("PlanValidator", "revalidate", "failure", "REVALIDATION_FAILED")
                break

            execution_results = await loop.run_in_executor(None, lambda: engine.execute_plan(corrected_plan))
            state.execution_results = execution_results
            state.edit_plan = corrected_plan
            plan = corrected_plan

            render_result = next((r for r in execution_results if r.operation == "render_video" and r.success), None)
            render_path = (render_result.result or {}).get("output_path") if render_result else render_path

            qa_result = await loop.run_in_executor(
                None, lambda: qa_critic.evaluate(user_request, plan, execution_results, render_path)
            )
            state.qa_result = qa_result.model_dump()
            add_log("QACritic", f"re_evaluate_{correction_count}", "success" if qa_result.passed else "failure")

        # -- STAGE 8: COMPLETE / GOOGLE CLOUD STORAGE BACKUP -------------------
        state.render_output_path = render_path

        # Google Cloud Storage Runtime Integration
        if render_path and os.path.exists(render_path):
            add_log("GoogleCloudStorage", "backup_render", "started")
            cloud_backup = google_cloud_agent_builder.backup_render(render_path)
            add_log("GoogleCloudStorage", "backup_render", "success" if cloud_backup.get("success") else "failure")

        if qa_result.passed:
            final_stage = WorkflowStage.COMPLETE
            final_msg = f"Complete! Quality score: {qa_result.quality_score:.0%}"
        else:
            has_valid_render = render_path and os.path.exists(render_path)
            if has_valid_render:
                final_stage = WorkflowStage.COMPLETE
                final_msg = f"Completed with limitations. Quality score: {qa_result.quality_score:.0%}."
            else:
                final_stage = WorkflowStage.FAILED
                fail_summary = qa_result.failures[0] if qa_result.failures else "Workflow failed to produce valid output"
                final_msg = f"Workflow failed: {fail_summary}"
                state.error = final_msg

        state.stage = final_stage
        state.completed_at = datetime.now(timezone.utc).isoformat()
        await emit(final_stage, final_msg, 100,
                   render_output_path=render_path,
                   qa_result=qa_result.model_dump(),
                   error=state.error)

        try:
            project_service.add_workflow_id(project_id, workflow_id)
        except Exception:
            pass

        op_logger.save(workflow_id)

    except Exception as e:
        state.error = str(e)
        state.stage = WorkflowStage.FAILED
        await emit(WorkflowStage.FAILED, f"Workflow error: {e}", 0)

    finally:
        state.completed_at = datetime.now(timezone.utc).isoformat()

    return state

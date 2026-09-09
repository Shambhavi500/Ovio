"""
DaVinci Resolve Adapter - central entry point for all Resolve operations.
All operations return a structured OperationResult.
"""
import time
from typing import Any, Optional
from app.core.schemas import OperationResult
from app.integrations.davinci.connection import get_resolve_instance, get_connection_error
from app.integrations.davinci.errors import ResolveErrorCode, is_recoverable
from app.integrations.davinci import project as proj_mod
from app.integrations.davinci import media as media_mod
from app.integrations.davinci import timeline as timeline_mod
from app.integrations.davinci import clips as clips_mod
from app.integrations.davinci import subtitles as subs_mod
from app.integrations.davinci import audio as audio_mod
from app.integrations.davinci import render as render_mod


OPERATION_MAP = {
    "create_project": proj_mod.create_project,
    "open_project": proj_mod.open_project,
    "inspect_project": proj_mod.inspect_project,
    "list_projects": proj_mod.list_projects,

    "import_media": media_mod.import_media,
    "inspect_media": media_mod.inspect_media,
    "create_bin": media_mod.create_bin,

    "create_timeline": timeline_mod.create_timeline,
    "configure_resolution": timeline_mod.configure_resolution,
    "configure_aspect_ratio": timeline_mod.configure_aspect_ratio,
    "configure_frame_rate": timeline_mod.configure_frame_rate,
    "validate_timeline": timeline_mod.validate_timeline,

    "add_clip_to_timeline": clips_mod.add_clip_to_timeline,
    "remove_clip_from_timeline": clips_mod.remove_clip_from_timeline,
    "trim_clip": clips_mod.trim_clip,
    "split_clip": clips_mod.split_clip,
    "move_clip": clips_mod.move_clip,
    "reorder_clips": clips_mod.reorder_clips,
    "set_clip_in": clips_mod.set_clip_in,
    "set_clip_out": clips_mod.set_clip_out,
    "add_transition": clips_mod.add_transition,

    "add_subtitles": subs_mod.add_subtitles,
    "add_text": subs_mod.add_text,
    "configure_subtitles": subs_mod.configure_subtitles,

    "normalize_audio": audio_mod.normalize_audio,
    "adjust_audio_level": audio_mod.adjust_audio_level,

    "render_video": render_mod.render_video,
    "monitor_render": render_mod.monitor_render,
    "inspect_render": render_mod.inspect_render,
    "validate_output": render_mod.validate_output,
}


import requests
from app.core.config import config


class ResolveAdapter:
    """
    Clean adapter wrapping all DaVinci Resolve operations.
    First dispatches to local worker (http://127.0.0.1:7799).
    Falls back to direct in-process DaVinciResolveScript if worker is not running.
    All calls are guarded; each returns OperationResult.
    """

    def execute(self, operation: str, parameters: dict) -> OperationResult:
        """
        Execute a single Resolve operation.
        Returns OperationResult (never raises).
        """
        t0 = time.time()

        # 1. Try local Resolve Worker via HTTP
        worker_url = getattr(config, "RESOLVE_WORKER_URL", "http://127.0.0.1:7799")
        worker_token = getattr(config, "OVIO_WORKER_TOKEN", "ovio-local-worker-token")

        try:
            resp = requests.post(
                f"{worker_url}/execute",
                json={"operation": operation, "parameters": parameters},
                headers={"X-OVIO-Token": worker_token, "Content-Type": "application/json"},
                timeout=15,
            )
            if resp.status_code == 200:
                data = resp.json()
                if data.get("success"):
                    return OperationResult(
                        success=True,
                        operation=operation,
                        result=data.get("result"),
                        duration_ms=data.get("duration_ms", int((time.time() - t0) * 1000)),
                    )
                else:
                    err_code = data.get("error_code", ResolveErrorCode.OPERATION_FAILED)
                    return OperationResult(
                        success=False,
                        operation=operation,
                        error_code=err_code,
                        message=data.get("message", "Worker operation failed"),
                        recoverable=is_recoverable(err_code),
                        duration_ms=data.get("duration_ms", int((time.time() - t0) * 1000)),
                    )
        except requests.exceptions.RequestException:
            # Worker not reachable, proceed to direct in-process execution fallback
            pass

        # 2. In-process direct execution fallback
        resolve = get_resolve_instance()
        if resolve is None:
            return OperationResult(
                success=False,
                operation=operation,
                error_code=ResolveErrorCode.RESOLVE_NOT_CONNECTED,
                message=(
                    get_connection_error() or
                    "Resolve worker not reachable on port 7799 and external scripting is restricted. "
                    "In DaVinci Resolve, run Workspace > Scripts > Utility > ovio_worker."
                ),
                recoverable=False,
                duration_ms=int((time.time() - t0) * 1000),
            )

        # Find handler
        handler = OPERATION_MAP.get(operation)
        if handler is None:
            return OperationResult(
                success=False,
                operation=operation,
                error_code=ResolveErrorCode.UNSUPPORTED_OPERATION,
                message=f"Operation '{operation}' is not supported.",
                recoverable=False,
                duration_ms=int((time.time() - t0) * 1000),
            )

        # Execute
        try:
            result_data = handler(resolve, **parameters)
            return OperationResult(
                success=True,
                operation=operation,
                result=result_data,
                duration_ms=int((time.time() - t0) * 1000),
            )
        except Exception as e:
            error_str = str(e)
            error_code = _classify_error(error_str)
            return OperationResult(
                success=False,
                operation=operation,
                error_code=error_code,
                message=error_str,
                recoverable=is_recoverable(error_code),
                duration_ms=int((time.time() - t0) * 1000),
            )


def _classify_error(error_str: str) -> str:
    error_lower = error_str.lower()
    if "not found" in error_lower or "does not exist" in error_lower:
        return ResolveErrorCode.OPERATION_FAILED
    if "import" in error_lower:
        return ResolveErrorCode.MEDIA_IMPORT_FAILED
    if "render" in error_lower:
        return ResolveErrorCode.RENDER_FAILED
    if "timeline" in error_lower:
        return ResolveErrorCode.TIMELINE_CREATE_FAILED
    return ResolveErrorCode.OPERATION_FAILED


# Singleton adapter
resolve_adapter = ResolveAdapter()

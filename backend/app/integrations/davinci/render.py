"""DaVinci Resolve — Render operations."""
import os
import time


RENDER_PRESETS = {
    "H.264 Master": "H.264 Master",
    "YouTube 1080p": "YouTube",
    "Vimeo 1080p": "Vimeo",
    "Instagram 1080p": "H.264 Master",
}

RENDER_TIMEOUT_SECONDS = 3600  # 1 hour max
POLL_INTERVAL = 5.0


def render_video(resolve, output_path: str, preset: str = "H.264 Master", **kwargs) -> dict:
    """
    Start rendering the current timeline using the specified preset.
    Returns immediately — use monitor_render to track progress.
    """
    pm = resolve.GetProjectManager()
    project = pm.GetCurrentProject()
    if project is None:
        raise RuntimeError("No project open.")

    timeline = project.GetCurrentTimeline()
    if timeline is None:
        raise RuntimeError("No current timeline to render.")

    # Ensure output directory exists
    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    # Set render settings
    render_settings = {
        "SelectAllFrames": True,
        "TargetDir": output_dir if output_dir else ".",
        "CustomName": os.path.basename(output_path).replace(".mp4", "").replace(".mov", ""),
    }

    # Try to use the specified preset
    resolve_preset = RENDER_PRESETS.get(preset, preset)
    try:
        project.LoadRenderPreset(resolve_preset)
    except Exception:
        pass  # Use current/default render preset if loading fails

    project.SetRenderSettings(render_settings)

    # Add to render queue and start
    project.AddRenderJob()
    success = project.StartRendering()

    if not success:
        raise RuntimeError("StartRendering() returned False — render job could not be started.")

    return {
        "status": "rendering_started",
        "output_path": output_path,
        "preset": preset,
    }


def monitor_render(resolve, timeout: int = RENDER_TIMEOUT_SECONDS, **kwargs) -> dict:
    """
    Wait for rendering to complete. Polls every POLL_INTERVAL seconds.
    Returns when done or timeout is reached.
    """
    pm = resolve.GetProjectManager()
    project = pm.GetCurrentProject()
    if project is None:
        raise RuntimeError("No project open.")

    deadline = time.time() + timeout
    while time.time() < deadline:
        status = project.GetRenderJobStatus(1)
        if status is None:
            break

        job_status = status.get("JobStatus", "")
        completion = status.get("CompletionPercentage", 0)

        if job_status in ("Complete", "Completed"):
            return {"status": "complete", "completion": 100}
        elif job_status in ("Failed", "Error"):
            raise RuntimeError(f"Render failed with status: {job_status}")
        elif job_status == "Cancelled":
            raise RuntimeError("Render was cancelled.")

        time.sleep(POLL_INTERVAL)

    raise TimeoutError(f"Render did not complete within {timeout}s.")


def inspect_render(resolve, **kwargs) -> dict:
    """Inspect the current render job status."""
    pm = resolve.GetProjectManager()
    project = pm.GetCurrentProject()
    if project is None:
        raise RuntimeError("No project open.")

    try:
        status = project.GetRenderJobStatus(1)
        return status or {"status": "no_render_job"}
    except Exception as e:
        return {"error": str(e)}


def validate_output(resolve, output_path: str, **kwargs) -> dict:
    """
    Verify that the rendered output file exists and is readable.
    """
    if not os.path.exists(output_path):
        raise RuntimeError(f"Render output not found: {output_path}")

    size = os.path.getsize(output_path)
    if size == 0:
        raise RuntimeError(f"Render output is empty (0 bytes): {output_path}")

    return {
        "valid": True,
        "output_path": output_path,
        "size_bytes": size,
        "size_mb": round(size / (1024 * 1024), 2),
    }

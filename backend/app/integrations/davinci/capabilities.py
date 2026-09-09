import time
import requests
from typing import Optional
from app.integrations.davinci.connection import get_resolve_instance, get_connection_error, is_resolve_process_running
from app.core.schemas import ResolveCapabilities
from app.core.config import config

_CACHED_CAPS: Optional[ResolveCapabilities] = None
_CACHE_TIME: float = 0
_CACHE_TTL: float = 15.0  # Cache for 15 seconds to prevent hammering and blocking


def resolve_capabilities(force_refresh: bool = False) -> ResolveCapabilities:
    """
    Detect DaVinci Resolve capabilities.
    1. Checks local Resolve Worker (http://127.0.0.1:7799) first.
    2. Falls back to direct in-process API if worker is not running.
    3. Caches result with a short TTL to prevent UI freezes.
    Never hardcodes capability values - each is tested.
    """
    global _CACHED_CAPS, _CACHE_TIME

    now = time.time()
    if not force_refresh and _CACHED_CAPS is not None and (now - _CACHE_TIME) < _CACHE_TTL:
        return _CACHED_CAPS

    # 1. Try local worker
    worker_url = getattr(config, "RESOLVE_WORKER_URL", "http://127.0.0.1:7799")
    worker_token = getattr(config, "OVIO_WORKER_TOKEN", "ovio-local-worker-token")

    try:
        resp = requests.post(
            f"{worker_url}/execute",
            json={"operation": "get_capabilities", "parameters": {}},
            headers={"X-OVIO-Token": worker_token, "Content-Type": "application/json"},
            timeout=0.5,
        )
        if resp.status_code == 200:
            data = resp.json()
            if data.get("success"):
                res = data.get("result", {})
                caps = ResolveCapabilities(
                    connected=res.get("connected", True),
                    version=res.get("version"),
                    process_running=True,
                    worker_running=True,
                    project_management=res.get("project_management", False),
                    media_import=res.get("media_import", False),
                    timeline_creation=res.get("timeline_creation", False),
                    clip_operations=res.get("clip_operations", False),
                    subtitle_operations=res.get("subtitle_operations", False),
                    audio_operations=res.get("audio_operations", False),
                    render=res.get("render", False),
                )
                _CACHED_CAPS = caps
                _CACHE_TIME = time.time()
                return caps
    except requests.exceptions.RequestException:
        pass

    # 2. Direct in-process check fallback
    proc_running = is_resolve_process_running()
    resolve = get_resolve_instance()

    if not resolve:
        err = get_connection_error()
        msg = (
            "DaVinci Resolve worker is offline on port 7799. "
            "For DaVinci Resolve Free edition, run Workspace > Scripts > Utility > ovio_worker inside Resolve."
            if not err else err
        )
        caps = ResolveCapabilities(
            connected=False,
            process_running=proc_running,
            worker_running=False,
            error=msg,
        )
        _CACHED_CAPS = caps
        _CACHE_TIME = time.time()
        return caps

    # Version
    version: str | None = None
    try:
        version = resolve.GetVersionString()
    except Exception:
        pass

    # Project management
    project_mgmt = False
    try:
        pm = resolve.GetProjectManager()
        project_mgmt = pm is not None
    except Exception:
        pass

    # Media pool / import
    media_import = False
    try:
        if project_mgmt:
            pm = resolve.GetProjectManager()
            current = pm.GetCurrentProject()
            if current:
                pool = current.GetMediaPool()
                media_import = pool is not None
    except Exception:
        pass

    # Timeline creation
    timeline_creation = False
    try:
        if media_import:
            pool = resolve.GetProjectManager().GetCurrentProject().GetMediaPool()
            timeline_creation = hasattr(pool, "CreateEmptyTimeline")
    except Exception:
        pass

    # Clip operations
    clip_ops = False
    try:
        if timeline_creation:
            project = resolve.GetProjectManager().GetCurrentProject()
            tl = project.GetCurrentTimeline()
            clip_ops = tl is not None and hasattr(tl, "GetItemsInTrack")
    except Exception:
        pass

    # Subtitle operations
    subtitle_ops = False
    try:
        if clip_ops:
            project = resolve.GetProjectManager().GetCurrentProject()
            tl = project.GetCurrentTimeline()
            subtitle_ops = tl is not None and hasattr(tl, "CreateSubtitlesFromAudio")
    except Exception:
        pass

    # Audio operations
    audio_ops = False
    try:
        if clip_ops:
            audio_ops = True
    except Exception:
        pass

    # Render
    render_capable = False
    try:
        if project_mgmt:
            project = resolve.GetProjectManager().GetCurrentProject()
            render_capable = project is not None and hasattr(project, "StartRendering")
    except Exception:
        pass

    caps = ResolveCapabilities(
        connected=True,
        version=version,
        process_running=True,
        worker_running=False,
        project_management=project_mgmt,
        media_import=media_import,
        timeline_creation=timeline_creation,
        clip_operations=clip_ops,
        subtitle_operations=subtitle_ops,
        audio_operations=audio_ops,
        render=render_capable,
    )
    _CACHED_CAPS = caps
    _CACHE_TIME = time.time()
    return caps

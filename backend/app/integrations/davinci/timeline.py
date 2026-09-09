"""DaVinci Resolve — Timeline operations."""


def create_timeline(resolve, name: str, **kwargs) -> dict:
    pm = resolve.GetProjectManager()
    project = pm.GetCurrentProject()
    pool = project.GetMediaPool()
    timeline = pool.CreateEmptyTimeline(name)
    if timeline is None:
        raise RuntimeError(f"Failed to create timeline '{name}'.")
    project.SetCurrentTimeline(timeline)
    return {"timeline_name": timeline.GetName()}


def configure_resolution(resolve, width: int, height: int, **kwargs) -> dict:
    pm = resolve.GetProjectManager()
    project = pm.GetCurrentProject()
    timeline = project.GetCurrentTimeline()
    if timeline is None:
        raise RuntimeError("No current timeline.")
    timeline.SetSetting("useCustomSettings", "1")
    timeline.SetSetting("timelineResolutionWidth", str(width))
    timeline.SetSetting("timelineResolutionHeight", str(height))
    return {"width": width, "height": height}


def configure_aspect_ratio(resolve, ratio: str, **kwargs) -> dict:
    """
    Configure aspect ratio by setting resolution.
    Supported: 16:9 (1920x1080), 9:16 (1080x1920), 1:1 (1080x1080), 4:3 (1440x1080).
    """
    RATIO_MAP = {
        "16:9": (1920, 1080),
        "9:16": (1080, 1920),
        "1:1": (1080, 1080),
        "4:3": (1440, 1080),
        "3:4": (1080, 1440),
        "21:9": (2560, 1080),
    }
    if ratio not in RATIO_MAP:
        raise RuntimeError(f"Unsupported aspect ratio: {ratio}. Supported: {list(RATIO_MAP.keys())}")

    w, h = RATIO_MAP[ratio]
    return configure_resolution(resolve, w, h)


def configure_frame_rate(resolve, fps: float, **kwargs) -> dict:
    pm = resolve.GetProjectManager()
    project = pm.GetCurrentProject()
    timeline = project.GetCurrentTimeline()
    if timeline is None:
        raise RuntimeError("No current timeline.")
    timeline.SetSetting("useCustomSettings", "1")
    timeline.SetSetting("timelineFrameRate", str(fps))
    return {"fps": fps}


def validate_timeline(resolve, **kwargs) -> dict:
    pm = resolve.GetProjectManager()
    project = pm.GetCurrentProject()
    if project is None:
        raise RuntimeError("No project open.")
    timeline = project.GetCurrentTimeline()
    if timeline is None:
        return {"valid": False, "error": "No current timeline."}
    name = timeline.GetName()
    duration = timeline.GetEndFrame() - timeline.GetStartFrame()
    track_count = timeline.GetTrackCount("video")
    return {
        "valid": True,
        "timeline_name": name,
        "duration_frames": duration,
        "video_tracks": track_count,
    }

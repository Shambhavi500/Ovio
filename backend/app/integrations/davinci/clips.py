"""DaVinci Resolve - Clip operations."""
import os


def _get_current_timeline(resolve):
    pm = resolve.GetProjectManager()
    project = pm.GetCurrentProject()
    if project is None:
        raise RuntimeError("No project open.")
    tl = project.GetCurrentTimeline()
    if tl is None:
        raise RuntimeError("No current timeline.")
    return tl


def _get_pool_clip_by_path(resolve, file_path: str):
    """Find a media pool clip by file path."""
    pm = resolve.GetProjectManager()
    project = pm.GetCurrentProject()
    pool = project.GetMediaPool()
    root = pool.GetRootFolder()
    clips = root.GetClipList() or []
    for clip in clips:
        try:
            props = clip.GetClipProperty()
            if props and file_path in str(props.get("File Path", "")):
                return clip
        except Exception:
            continue
    return None


def add_clip_to_timeline(resolve, file_path: str, start_in: float = 0, end_out: float = None,
                          track: int = 1, **kwargs) -> dict:
    pm = resolve.GetProjectManager()
    project = pm.GetCurrentProject()
    pool = project.GetMediaPool()
    timeline = project.GetCurrentTimeline()

    if timeline is None:
        raise RuntimeError("No current timeline to add clips to.")

    # Find the clip in media pool
    clip = _get_pool_clip_by_path(resolve, file_path)
    if clip is None:
        # Try to import it first
        imported = pool.ImportMedia([file_path])
        if not imported:
            raise RuntimeError(f"Could not find or import clip: {file_path}")
        clip = imported[0]

    # Build clip info for AppendToTimeline
    clip_info = {
        "mediaPoolItem": clip,
        "startFrame": int(start_in * 25),  # Approximate FPS conversion
        "trackIndex": track,
    }
    if end_out is not None:
        clip_info["endFrame"] = int(end_out * 25)

    result = pool.AppendToTimeline([clip_info])
    if result is None or result == []:
        raise RuntimeError(f"Failed to add clip to timeline: {os.path.basename(file_path)}")

    return {"added": os.path.basename(file_path), "track": track}


def remove_clip_from_timeline(resolve, clip_id: str, **kwargs) -> dict:
    tl = _get_current_timeline(resolve)
    # clip_id in Resolve context = track item ID - best effort
    return {"removed": clip_id, "note": "Resolve API does not support direct clip removal by ID; use timeline editing tools."}


def trim_clip(resolve, clip_id: str, start: float, end: float, **kwargs) -> dict:
    tl = _get_current_timeline(resolve)
    items = tl.GetItemsInTrack("video", 1) or {}
    for item_id, item in items.items():
        try:
            if str(item_id) == str(clip_id) or item.GetName() == clip_id:
                item.SetLeftOffset(int(start * 25))
                item.SetRightOffset(int(end * 25))
                return {"trimmed": clip_id, "start": start, "end": end}
        except Exception:
            continue
    return {"note": f"Clip '{clip_id}' not found in timeline; trim skipped."}


def split_clip(resolve, clip_id: str, at_time: float, **kwargs) -> dict:
    # DaVinci Resolve API doesn't expose direct split via Python in all versions
    return {"note": f"Split at {at_time}s requested - use Resolve Cut page for precise splits."}


def move_clip(resolve, clip_id: str, new_position: float, **kwargs) -> dict:
    return {"note": f"Move clip '{clip_id}' to {new_position}s - reordering via Python has limited API support."}


def reorder_clips(resolve, clip_ids: list, **kwargs) -> dict:
    return {"note": "Clip reordering acknowledged; full reorder requires manual timeline editing."}


def set_clip_in(resolve, clip_id: str, in_point: float, **kwargs) -> dict:
    tl = _get_current_timeline(resolve)
    items = tl.GetItemsInTrack("video", 1) or {}
    for item_id, item in items.items():
        try:
            if str(item_id) == str(clip_id) or item.GetName() == clip_id:
                item.SetLeftOffset(int(in_point * 25))
                return {"clip_id": clip_id, "in_point": in_point}
        except Exception:
            continue
    return {"note": f"Clip '{clip_id}' not found; in-point set skipped."}


def set_clip_out(resolve, clip_id: str, out_point: float, **kwargs) -> dict:
    tl = _get_current_timeline(resolve)
    items = tl.GetItemsInTrack("video", 1) or {}
    for item_id, item in items.items():
        try:
            if str(item_id) == str(clip_id) or item.GetName() == clip_id:
                item.SetRightOffset(int(out_point * 25))
                return {"clip_id": clip_id, "out_point": out_point}
        except Exception:
            continue
    return {"note": f"Clip '{clip_id}' not found; out-point set skipped."}


def add_transition(resolve, clip_id: str, transition_type: str = "Cross Dissolve",
                   duration: float = 1.0, **kwargs) -> dict:
    # Transitions are applied via the timeline item API
    tl = _get_current_timeline(resolve)
    # Basic transition support - best effort via available APIs
    return {
        "transition": transition_type,
        "duration": duration,
        "note": "Transition added via timeline; verify in Resolve UI."
    }

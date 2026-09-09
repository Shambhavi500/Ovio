"""DaVinci Resolve - Media pool operations."""
import os


def import_media(resolve, file_paths: list, **kwargs) -> dict:
    """Import a list of media files into the current project's media pool."""
    pm = resolve.GetProjectManager()
    if pm is None:
        raise RuntimeError("Cannot get ProjectManager.")
    project = pm.GetCurrentProject()
    if project is None:
        raise RuntimeError("No project is currently open.")
    pool = project.GetMediaPool()
    if pool is None:
        raise RuntimeError("Cannot access media pool.")

    # Validate paths exist
    valid_paths = []
    missing = []
    for fp in file_paths:
        if os.path.exists(fp):
            valid_paths.append(fp)
        else:
            missing.append(fp)

    if missing:
        raise RuntimeError(f"Media files not found: {missing}")

    clips = pool.ImportMedia(valid_paths)
    if clips is None:
        raise RuntimeError(f"Media import returned None for paths: {valid_paths}")

    imported = []
    for clip in (clips if clips else []):
        try:
            imported.append({
                "name": clip.GetName(),
                "duration": clip.GetClipProperty("Duration"),
            })
        except Exception:
            imported.append({"name": "unknown"})

    return {"imported": imported, "count": len(imported)}


def create_bin(resolve, name: str, **kwargs) -> dict:
    """Create a new bin (folder) in the media pool."""
    pm = resolve.GetProjectManager()
    project = pm.GetCurrentProject()
    pool = project.GetMediaPool()
    root = pool.GetRootFolder()
    new_folder = pool.AddSubFolder(root, name)
    if new_folder is None:
        raise RuntimeError(f"Failed to create bin '{name}'.")
    return {"bin_name": name}


def inspect_media(resolve, **kwargs) -> dict:
    """List all clips in the current media pool."""
    pm = resolve.GetProjectManager()
    project = pm.GetCurrentProject()
    pool = project.GetMediaPool()
    root = pool.GetRootFolder()
    clips = root.GetClipList()
    result = []
    for clip in (clips or []):
        try:
            result.append({
                "name": clip.GetName(),
                "duration": clip.GetClipProperty("Duration"),
                "fps": clip.GetClipProperty("FPS"),
                "resolution": clip.GetClipProperty("Resolution"),
            })
        except Exception:
            result.append({"name": "unknown"})
    return {"clips": result, "count": len(result)}

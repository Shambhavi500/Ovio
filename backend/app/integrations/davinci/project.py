"""DaVinci Resolve — Project operations."""


def create_project(resolve, name: str, **kwargs) -> dict:
    pm = resolve.GetProjectManager()
    if pm is None:
        raise RuntimeError("Cannot get ProjectManager.")
    project = pm.CreateProject(name)
    if project is None:
        raise RuntimeError(f"Failed to create project '{name}'.")
    return {"project_name": project.GetName()}


def open_project(resolve, name: str, **kwargs) -> dict:
    pm = resolve.GetProjectManager()
    if pm is None:
        raise RuntimeError("Cannot get ProjectManager.")
    project = pm.LoadProject(name)
    if project is None:
        raise RuntimeError(f"Failed to open project '{name}'. Project may not exist.")
    return {"project_name": project.GetName()}


def list_projects(resolve, **kwargs) -> dict:
    pm = resolve.GetProjectManager()
    if pm is None:
        raise RuntimeError("Cannot get ProjectManager.")
    folders = pm.GetProjectListInCurrentFolder()
    return {"projects": list(folders) if folders else []}


def inspect_project(resolve, **kwargs) -> dict:
    pm = resolve.GetProjectManager()
    if pm is None:
        raise RuntimeError("Cannot get ProjectManager.")
    project = pm.GetCurrentProject()
    if project is None:
        raise RuntimeError("No project is currently open.")
    timeline_count = project.GetTimelineCount()
    current_tl = project.GetCurrentTimeline()
    return {
        "project_name": project.GetName(),
        "timeline_count": timeline_count,
        "current_timeline": current_tl.GetName() if current_tl else None,
    }

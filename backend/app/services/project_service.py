"""
OVIO Project Service.
CRUD for OVIO projects. State persisted as JSON in OVIO_PROJECT_ROOT.
"""
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from app.core.schemas import Project, MediaFile, EditPlan
from app.core.config import config


PROJECT_ROOT = Path(config.OVIO_PROJECT_ROOT)


def _project_path(project_id: str) -> Path:
    return PROJECT_ROOT / project_id / "project.json"


def _load(project_id: str) -> Project:
    path = _project_path(project_id)
    if not path.exists():
        raise FileNotFoundError(f"Project '{project_id}' not found.")
    data = json.loads(path.read_text(encoding="utf-8"))
    return Project(**data)


def _save(project: Project) -> None:
    path = _project_path(project.id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(project.model_dump_json(indent=2), encoding="utf-8")


def create_project(name: str) -> Project:
    """Create a new OVIO project."""
    now = datetime.now(timezone.utc).isoformat()
    project = Project(
        id=str(uuid.uuid4()),
        name=name,
        created_at=now,
        updated_at=now,
    )
    _save(project)
    return project


def get_project(project_id: str) -> Project:
    return _load(project_id)


def list_projects() -> list[Project]:
    projects = []
    if not PROJECT_ROOT.exists():
        return []
    for p in PROJECT_ROOT.iterdir():
        proj_file = p / "project.json"
        if proj_file.exists():
            try:
                data = json.loads(proj_file.read_text(encoding="utf-8"))
                projects.append(Project(**data))
            except Exception:
                continue
    # Sort by updated_at descending
    projects.sort(key=lambda p: p.updated_at, reverse=True)
    return projects


def update_media(project_id: str, media_files: list[MediaFile]) -> Project:
    project = _load(project_id)
    project.media_files = media_files
    project.updated_at = datetime.now(timezone.utc).isoformat()
    _save(project)
    return project


def add_media(project_id: str, new_media: list[MediaFile]) -> Project:
    """Add or merge media files into a project."""
    project = _load(project_id)
    existing_paths = {m.path: m for m in project.media_files}
    for m in new_media:
        existing_paths[m.path] = m
    project.media_files = list(existing_paths.values())
    project.updated_at = datetime.now(timezone.utc).isoformat()
    _save(project)
    return project


def add_edit_plan(project_id: str, plan: EditPlan) -> Project:
    project = _load(project_id)
    project.edit_plans.append(plan)
    project.updated_at = datetime.now(timezone.utc).isoformat()
    _save(project)
    return project


def add_workflow_id(project_id: str, workflow_id: str) -> Project:
    project = _load(project_id)
    project.workflow_history.append(workflow_id)
    project.updated_at = datetime.now(timezone.utc).isoformat()
    _save(project)
    return project


def rename_project(project_id: str, new_name: str) -> Project:
    """Rename an existing project."""
    project = _load(project_id)
    project.name = new_name.strip()
    project.updated_at = datetime.now(timezone.utc).isoformat()
    _save(project)
    return project


def save_uploaded_media(project_id: str, filename: str, content: bytes) -> Path:
    """Save an uploaded media file to the project's media folder."""
    project_dir = PROJECT_ROOT / project_id / "media"
    project_dir.mkdir(parents=True, exist_ok=True)
    file_path = project_dir / filename
    file_path.write_bytes(content)
    return file_path


def delete_project(project_id: str) -> bool:
    import shutil
    path = _project_path(project_id).parent
    if path.exists():
        shutil.rmtree(path)
        return True
    return False


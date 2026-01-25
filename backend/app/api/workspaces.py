from datetime import datetime
from fastapi import APIRouter, HTTPException, UploadFile, File
from app.models.schemas import WorkspaceCreate, WorkspaceOut, ValidationReport
from app.services import storage
from app.services.ingest import parse_file
from app.services.validate import validate_files
from app.config import settings
from pathlib import Path

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.post("", response_model=WorkspaceOut)
def create_workspace(payload: WorkspaceCreate):
    workspace_id = storage.new_id()
    workspace = {
        "id": workspace_id,
        "name": payload.name,
        "created_at": datetime.utcnow(),
    }
    storage.WORKSPACES[workspace_id] = workspace
    storage.WORKSPACE_FILES[workspace_id] = {}
    return WorkspaceOut(**workspace)


@router.get("", response_model=list[WorkspaceOut])
def list_workspaces():
    return [WorkspaceOut(**ws) for ws in storage.WORKSPACES.values()]


@router.get("/{workspace_id}", response_model=WorkspaceOut)
def get_workspace(workspace_id: str):
    ws = storage.WORKSPACES.get(workspace_id)
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return WorkspaceOut(**ws)


@router.post("/{workspace_id}/setup/upload")
def upload_setup_file(workspace_id: str, file: UploadFile = File(...)):
    if workspace_id not in storage.WORKSPACES:
        raise HTTPException(status_code=404, detail="Workspace not found")
    content = file.file.read()
    upload_root = Path(settings.upload_dir)
    ws_dir = upload_root / "workspaces" / workspace_id
    ws_dir.mkdir(parents=True, exist_ok=True)
    target_path = ws_dir / file.filename
    target_path.write_bytes(content)
    parsed = parse_file(file.filename, content)
    parsed["path"] = str(target_path)
    storage.WORKSPACE_FILES[workspace_id][file.filename] = parsed
    return {"status": "ok", "file": {"name": parsed["name"], "rows": parsed["rows"]}}


@router.post("/{workspace_id}/setup/validate", response_model=ValidationReport)
def validate_setup(workspace_id: str):
    if workspace_id not in storage.WORKSPACES:
        raise HTTPException(status_code=404, detail="Workspace not found")
    report = validate_files(storage.WORKSPACE_FILES.get(workspace_id, {}), mode="setup")
    return report

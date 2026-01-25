from datetime import datetime
from pathlib import Path
import shutil
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse
from app.models.schemas import RunCreate, RunOut, ValidationReport, ComputeResult
from app.services import storage
from app.services.ingest import parse_file
from app.services.validate import validate_files
from app.services.compute import compute_plan
from app.services.export import export_xlsx
from app.config import settings

router = APIRouter(prefix="/runs", tags=["runs"])


@router.post("", response_model=RunOut)
def create_run(payload: RunCreate):
    workspace_id = payload.workspace_id
    if not workspace_id:
        existing = next(iter(storage.WORKSPACES.values()), None)
        if existing:
            workspace_id = existing["id"]
        else:
            workspace_id = storage.new_id()
            storage.WORKSPACES[workspace_id] = {
                "id": workspace_id,
                "name": "Default workspace",
                "created_at": datetime.utcnow(),
            }
            storage.WORKSPACE_FILES[workspace_id] = {}
    run_id = storage.new_id()
    run = {
        "id": run_id,
        "name": payload.name,
        "status": "created",
        "created_at": datetime.utcnow(),
        "summary": {},
        "workspace_id": workspace_id,
    }
    storage.RUNS[run_id] = run
    storage.RUN_FILES[run_id] = {}
    return RunOut(**run)


@router.get("", response_model=list[RunOut])
def list_runs():
    return [RunOut(**run) for run in storage.RUNS.values()]


@router.get("/{run_id}", response_model=RunOut)
def get_run(run_id: str):
    run = storage.RUNS.get(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return RunOut(**run)


@router.post("/{run_id}/upload")
def upload_file(run_id: str, file: UploadFile = File(...)):
    if run_id not in storage.RUNS:
        raise HTTPException(status_code=404, detail="Run not found")
    content = file.file.read()
    upload_root = Path(settings.upload_dir)
    run_dir = upload_root / "runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    target_path = run_dir / file.filename
    target_path.write_bytes(content)
    parsed = parse_file(file.filename, content)
    parsed["path"] = str(target_path)
    storage.RUN_FILES[run_id][file.filename] = parsed
    storage.RUNS[run_id]["status"] = "uploaded"
    return {"status": "ok", "file": {"name": parsed["name"], "rows": parsed["rows"]}}


@router.post("/{run_id}/validate", response_model=ValidationReport)
def validate_run(run_id: str):
    if run_id not in storage.RUNS:
        raise HTTPException(status_code=404, detail="Run not found")
    report = validate_files(storage.RUN_FILES.get(run_id, {}), mode="run")
    storage.RUNS[run_id]["status"] = "validated"
    return report


@router.post("/{run_id}/compute", response_model=ComputeResult)
def compute_run(run_id: str):
    if run_id not in storage.RUNS:
        raise HTTPException(status_code=404, detail="Run not found")
    workspace_id = storage.RUNS[run_id].get("workspace_id")
    setup_files = storage.WORKSPACE_FILES.get(workspace_id, {}) if workspace_id else {}
    result = compute_plan(setup_files, storage.RUN_FILES.get(run_id, {}))
    storage.RUN_RESULTS[run_id] = result
    storage.RUNS[run_id]["status"] = "computed"
    storage.RUNS[run_id]["summary"] = result.get("kpis", {})
    return result


@router.get("/{run_id}/export.xlsx")
def export_run(run_id: str):
    result = storage.RUN_RESULTS.get(run_id)
    if not result:
        raise HTTPException(status_code=404, detail="Run not computed")
    file = export_xlsx(result)
    return StreamingResponse(file, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@router.delete("/{run_id}")
def delete_run(run_id: str):
    if run_id not in storage.RUNS:
        raise HTTPException(status_code=404, detail="Run not found")
    upload_root = Path(settings.upload_dir)
    run_dir = upload_root / "runs" / run_id
    if run_dir.exists() and run_dir.is_dir():
        shutil.rmtree(run_dir)
    storage.RUNS.pop(run_id, None)
    storage.RUN_FILES.pop(run_id, None)
    storage.RUN_RESULTS.pop(run_id, None)
    return {"status": "deleted"}

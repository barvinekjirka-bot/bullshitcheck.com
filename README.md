# Planning Firefighter Copilot (v2)

Excel-first manufacturing constraint explainer and action list. This repo provides a FastAPI backend and a Next.js frontend scaffold aligned with the product spec.

## Structure

- `backend/app`: FastAPI app (auth, runs, rules, compute stubs)
- `frontend/app`: Next.js App Router UI (Welcome, Upload, Dashboard, Action List, Rules)
- `sample_data/`: placeholder for CSV/XLSX templates

## Quick start (local)

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Docker:

```bash
docker-compose up --build
```

## API (current scaffold)

- Auth: `POST /auth/register`, `POST /auth/login`, `GET /auth/me`
- Workspaces: `POST /workspaces`, `GET /workspaces`, `GET /workspaces/{id}`, `POST /workspaces/{id}/setup/upload`, `POST /workspaces/{id}/setup/validate`
- Runs: `POST /runs` (with `workspace_id`), `POST /runs/{id}/upload`, `POST /runs/{id}/validate`, `POST /runs/{id}/compute`, `GET /runs`, `GET /runs/{id}`, `GET /runs/{id}/export.xlsx`, `DELETE /runs/{id}`
- Rules: `GET/POST/PUT/DELETE /rules/{rule_type}`

## Notes

The compute engine uses setup master data (workspace) plus weekly run inputs. It includes deterministic checks for capacity/setup, time windows, campaigns, shared resources, materials, MOQ/pack, and frozen constraints. Extend `backend/app/services/compute.py` for richer sequencing and multi-week heuristics.

Uploads are stored locally under `backend/uploads/workspaces/<workspace_id>/` and `backend/uploads/runs/<run_id>/` and are not committed to git.

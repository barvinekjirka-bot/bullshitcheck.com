from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api.auth import router as auth_router
from app.api.runs import router as runs_router
from app.api.rules import router as rules_router
from app.api.workspaces import router as workspaces_router
from app.api.analyze import router as analyze_router

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.allowed_origins],
    allow_credentials=True,
    allow_methods=["*"] ,
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(runs_router)
app.include_router(rules_router)
app.include_router(workspaces_router)
app.include_router(analyze_router)


@app.get("/")
def root():
    return {"status": "ok", "app": settings.app_name}

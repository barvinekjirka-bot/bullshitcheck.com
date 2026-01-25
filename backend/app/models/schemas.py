from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserIn(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: str
    email: str
    role: str


class RunCreate(BaseModel):
    name: str = Field(default="New run")
    workspace_id: Optional[str] = None


class WorkspaceCreate(BaseModel):
    name: str = Field(default="New workspace")


class WorkspaceOut(BaseModel):
    id: str
    name: str
    created_at: datetime


class RunOut(BaseModel):
    id: str
    name: str
    status: str
    created_at: datetime
    summary: Dict[str, Any] = Field(default_factory=dict)
    workspace_id: Optional[str] = None


class FileSummary(BaseModel):
    name: str
    rows: int
    columns: List[str]


class ValidationIssue(BaseModel):
    severity: str
    message: str
    suggestion: Optional[str] = None


class ValidationReport(BaseModel):
    score: int
    issues: List[ValidationIssue]
    file_summaries: List[FileSummary]


class ActionRow(BaseModel):
    week: str
    line: str
    sku: str
    qty: float
    status: str
    primary_constraint: str
    deficit: str
    earliest_feasible_week: Optional[str] = None
    recommended_fix: str


class ComputeResult(BaseModel):
    kpis: Dict[str, Any]
    constraints: List[Dict[str, Any]]
    actions: List[ActionRow]


class RuleItem(BaseModel):
    id: Optional[str] = None
    data: Dict[str, Any]
    valid_from_week: Optional[str] = None
    valid_to_week: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

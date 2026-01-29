from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from typing import Literal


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


class AnalyzeTextRequest(BaseModel):
    text: str
    tone: Literal["polite", "direct", "brutal"] = "brutal"
    input_style: Literal["plain", "structured"] = "structured"
    mode: Literal["executive", "audit"] = "audit"
    evidence_keywords: Optional[List[str]] = None


class IssueItem(BaseModel):
    type: Literal["vague_language", "missing_anchor", "non_actionable", "contradiction"]
    severity: Literal["high", "medium", "low"]
    location: str
    missing: List[Literal["metric", "time_period", "baseline", "action"]]
    why: str
    fix: str
    claim_id: Optional[str] = None
    tags: Optional[List[str]] = None


class AnalyzeTextResponse(BaseModel):
    mode: Literal["executive", "audit"]
    score: int
    label: Literal["SOLID", "QUESTIONABLE", "RISKY"]
    counts: Dict[str, int]
    raw_points: int
    score_base: int
    hard_rules: Dict[str, bool]
    top_issues: List[Dict[str, Any]]
    issues: List[IssueItem]
    summary: Dict[str, int]

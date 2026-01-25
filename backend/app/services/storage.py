import uuid
from typing import Dict, Any


WORKSPACES: Dict[str, Dict[str, Any]] = {}
WORKSPACE_FILES: Dict[str, Dict[str, Any]] = {}
RUNS: Dict[str, Dict[str, Any]] = {}
RUN_FILES: Dict[str, Dict[str, Any]] = {}
RUN_RESULTS: Dict[str, Dict[str, Any]] = {}

USERS: Dict[str, Dict[str, Any]] = {}
RULES: Dict[str, Dict[str, Any]] = {
    "families": {},
    "campaigns": {},
    "setup-matrix": {},
    "cleaning": {},
    "time-windows": {},
    "resources": {},
    "sku-resource-usage": {},
    "frozen": {},
}


def new_id() -> str:
    return str(uuid.uuid4())

from datetime import datetime
from fastapi import APIRouter, HTTPException
from app.models.schemas import RuleItem
from app.services import storage

router = APIRouter(prefix="/rules", tags=["rules"])


def _store(rule_type: str):
    if rule_type not in storage.RULES:
        raise HTTPException(status_code=404, detail="Unknown rule type")
    return storage.RULES[rule_type]


@router.get("/{rule_type}")
def list_rules(rule_type: str):
    return list(_store(rule_type).values())


@router.post("/{rule_type}")
def create_rule(rule_type: str, item: RuleItem):
    rules = _store(rule_type)
    rule_id = storage.new_id()
    now = datetime.utcnow().isoformat()
    payload = item.dict()
    payload.update({"id": rule_id, "created_at": now, "updated_at": now})
    rules[rule_id] = payload
    return payload


@router.put("/{rule_type}/{rule_id}")
def update_rule(rule_type: str, rule_id: str, item: RuleItem):
    rules = _store(rule_type)
    if rule_id not in rules:
        raise HTTPException(status_code=404, detail="Rule not found")
    payload = item.dict()
    payload.update({"id": rule_id, "updated_at": datetime.utcnow().isoformat()})
    rules[rule_id] = payload
    return payload


@router.delete("/{rule_type}/{rule_id}")
def delete_rule(rule_type: str, rule_id: str):
    rules = _store(rule_type)
    if rule_id not in rules:
        raise HTTPException(status_code=404, detail="Rule not found")
    del rules[rule_id]
    return {"status": "deleted"}

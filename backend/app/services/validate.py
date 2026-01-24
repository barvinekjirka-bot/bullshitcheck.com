from typing import Dict, List

REQUIRED_TEMPLATES = {
    "demand": ["week", "sku", "qty"],
    "production_plan": ["week", "sku", "line", "qty"],
    "inventory": ["sku", "on_hand_qty"],
    "inbound": ["week", "sku", "qty"],
    "bom": ["fg_sku", "component_sku", "usage_per_fg"],
    "capacities": ["week", "line", "available_hours"],
    "rates": ["sku", "line", "rate_per_hour"],
    "family_map": ["sku", "family"],
}


def infer_template(filename: str) -> str:
    base = filename.lower().split(".")[0]
    for key in REQUIRED_TEMPLATES:
        if key in base:
            return key
    return "unknown"


def validate_files(files: Dict[str, Dict]) -> Dict:
    issues: List[Dict] = []
    summaries = []
    missing_required = 0

    for item in files.values():
        template = infer_template(item["name"])
        columns = [c.lower().strip() for c in item["columns"]]
        summaries.append({
            "name": item["name"],
            "rows": item["rows"],
            "columns": item["columns"],
        })
        if template in REQUIRED_TEMPLATES:
            required = REQUIRED_TEMPLATES[template]
            missing = [c for c in required if c not in columns]
            if missing:
                missing_required += len(missing)
                issues.append({
                    "severity": "error",
                    "message": f"Missing columns in {item['name']}: {', '.join(missing)}",
                    "suggestion": "Map or rename the columns to canonical names.",
                })
    score = max(10, 100 - missing_required * 8)
    if not issues:
        issues.append({
            "severity": "ok",
            "message": "Data looks good. No blocking issues found.",
            "suggestion": None,
        })
    return {"score": score, "issues": issues, "file_summaries": summaries}

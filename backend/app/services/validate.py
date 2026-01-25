from typing import Dict, List

SETUP_TEMPLATES = {
    "setup_skus": ["sku", "family"],
    "setup_lines": ["line", "default_available_hours_per_week"],
    "setup_rates": ["sku", "line", "rate_per_hour"],
    "setup_bom": ["fg_sku", "component_sku", "usage_per_fg"],
}

RUN_TEMPLATES = {
    "run_demand": ["week", "sku", "qty"],
    "run_inventory": ["sku", "on_hand_qty"],
    "run_inbound": ["week", "sku", "qty"],
    "run_production_plan": ["week", "sku", "line", "qty"],
}


def infer_template(filename: str) -> str:
    base = filename.lower().split(".")[0]
    for key in list(SETUP_TEMPLATES.keys()) + list(RUN_TEMPLATES.keys()):
        if key == base or key in base:
            return key
    return "unknown"


def validate_files(files: Dict[str, Dict], mode: str = "run") -> Dict:
    issues: List[Dict] = []
    summaries = []
    missing_required = 0
    present_templates = set()

    templates = SETUP_TEMPLATES if mode == "setup" else RUN_TEMPLATES
    for item in files.values():
        template = infer_template(item["name"])
        if template in templates:
            present_templates.add(template)
        columns = [c.lower().strip() for c in item["columns"]]
        summaries.append({
            "name": item["name"],
            "rows": item["rows"],
            "columns": item["columns"],
        })
        if template in templates:
            required = templates[template]
            missing = [c for c in required if c not in columns]
            if missing:
                missing_required += len(missing)
                issues.append({
                    "severity": "error",
                    "message": f"Missing columns in {item['name']}: {', '.join(missing)}",
                    "suggestion": "Map or rename the columns to canonical names.",
                })
    missing_templates = [k for k in templates.keys() if k not in present_templates]
    if missing_templates:
        issues.append({
            "severity": "warning",
            "message": f"Missing templates: {', '.join(missing_templates)}",
            "suggestion": "Upload the missing CSVs to get full constraint coverage.",
        })
    score = max(10, 100 - missing_required * 8)
    if not issues:
        issues.append({
            "severity": "ok",
            "message": "Data looks good. No blocking issues found.",
            "suggestion": None,
        })
    return {"score": score, "issues": issues, "file_summaries": summaries}

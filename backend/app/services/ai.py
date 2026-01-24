from typing import List, Dict


def suggest_column_mapping(headers: List[str]) -> Dict[str, str]:
    mapping = {}
    for h in headers:
        key = h.lower().strip()
        if "qty" in key:
            mapping[h] = "qty"
        elif key in {"week", "week_id"}:
            mapping[h] = "week"
        elif key in {"sku", "item"}:
            mapping[h] = "sku"
        elif key in {"line", "machine"}:
            mapping[h] = "line"
    return mapping


def meeting_pack(summary: Dict, actions: List[Dict]) -> str:
    return (
        "Meeting pack (draft):\n"
        f"Top issues: {summary.get('infeasible_count', 0)} infeasible orders.\n"
        f"Overload hours: {summary.get('capacity_overload_hours', 0)}.\n"
        "Next steps: review the top action rows and decide replan vs overtime."
    )

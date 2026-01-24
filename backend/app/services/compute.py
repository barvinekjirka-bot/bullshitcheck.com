from typing import Dict, Any, List
import pandas as pd


def _get_df(files: Dict[str, Dict[str, Any]], key: str) -> pd.DataFrame:
    for item in files.values():
        name = item["name"].lower()
        if key in name:
            return item["data"]
    return pd.DataFrame()


def compute_plan(files: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    production = _get_df(files, "production_plan")
    rates = _get_df(files, "rates")
    capacities = _get_df(files, "capacities")

    actions: List[Dict[str, Any]] = []
    constraints: List[Dict[str, Any]] = []

    if production.empty or rates.empty or capacities.empty:
        return {
            "kpis": {
                "infeasible_count": 0,
                "capacity_overload_hours": 0,
                "material_deficits": 0,
                "setup_clean_loss": 0,
            },
            "constraints": [
                {
                    "type": "missing_inputs",
                    "message": "Upload production_plan, rates, and capacities to compute feasibility.",
                }
            ],
            "actions": [],
        }

    rates_keyed = rates.set_index(["sku", "line"]) if {"sku", "line"}.issubset(rates.columns) else rates
    cap_keyed = capacities.set_index(["week", "line"]) if {"week", "line"}.issubset(capacities.columns) else capacities

    overload_total = 0.0
    infeasible = 0

    for _, row in production.iterrows():
        week = str(row.get("week"))
        sku = str(row.get("sku"))
        line = str(row.get("line"))
        qty = float(row.get("qty", 0) or 0)

        rate = None
        if not rates_keyed.empty and (sku, line) in rates_keyed.index:
            rate = float(rates_keyed.loc[(sku, line)]["rate_per_hour"])
        if not rate:
            rate = 1.0

        required_hours = qty / rate if rate else qty
        available = None
        if not cap_keyed.empty and (week, line) in cap_keyed.index:
            available = float(cap_keyed.loc[(week, line)]["available_hours"])
        if available is None:
            available = required_hours

        deficit = required_hours - available
        status = "OK"
        primary_constraint = "None"
        if deficit > 0:
            status = "INFEASIBLE"
            primary_constraint = "Capacity overload"
            infeasible += 1
            overload_total += deficit
            constraints.append({
                "type": "capacity",
                "week": week,
                "line": line,
                "hours_over": round(deficit, 2),
            })

        actions.append({
            "week": week,
            "line": line,
            "sku": sku,
            "qty": qty,
            "status": status,
            "primary_constraint": primary_constraint,
            "deficit": f"{max(deficit, 0):.2f} h",
            "earliest_feasible_week": None,
            "recommended_fix": "A: Move to next available week" if deficit > 0 else "OK",
        })

    return {
        "kpis": {
            "infeasible_count": infeasible,
            "capacity_overload_hours": round(overload_total, 2),
            "material_deficits": 0,
            "setup_clean_loss": 0,
        },
        "constraints": constraints,
        "actions": actions,
    }

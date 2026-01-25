from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Any, List, Optional, Tuple
import re
import pandas as pd

WEEK_RE = re.compile(r"^(?P<year>\d{4})-?W(?P<week>\d{1,2})$")


@dataclass
class WeekKey:
    year: int
    week: int

    def as_tuple(self) -> Tuple[int, int]:
        return (self.year, self.week)


def _parse_week(value: Any) -> Optional[WeekKey]:
    if value is None:
        return None
    text = str(value).strip()
    match = WEEK_RE.match(text)
    if not match:
        return None
    return WeekKey(year=int(match.group("year")), week=int(match.group("week")))


def _week_in_range(week: str, start: Optional[str], end: Optional[str]) -> bool:
    if not start and not end:
        return True
    wk = _parse_week(week)
    if wk is None:
        return True
    if start:
        st = _parse_week(start)
        if st and wk.as_tuple() < st.as_tuple():
            return False
    if end:
        en = _parse_week(end)
        if en and wk.as_tuple() > en.as_tuple():
            return False
    return True


def _normalize(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    return df


def _get_df(files: Dict[str, Dict[str, Any]], key: str) -> pd.DataFrame:
    for item in files.values():
        name = item["name"].lower()
        base = name.split(".")[0]
        if key == base or key in base:
            return _normalize(item["data"])
    return pd.DataFrame()


def _week_sort_key(value: Any) -> Tuple[int, int, str]:
    wk = _parse_week(value)
    if wk:
        return (wk.year, wk.week, str(value))
    return (9999, 99, str(value))


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _map_lookup(df: pd.DataFrame, keys: List[str], value_col: str) -> Dict[Tuple[str, ...], Any]:
    if df.empty or not set(keys).issubset(df.columns) or value_col not in df.columns:
        return {}
    df = df.dropna(subset=keys)
    return {
        tuple(str(row[k]) for k in keys): row[value_col] for _, row in df.iterrows()
    }


def _avg_setup_by_line(changeovers: pd.DataFrame) -> Dict[str, float]:
    if changeovers.empty or "line" not in changeovers.columns:
        return {}
    if "setup_hours" not in changeovers.columns:
        return {}
    grouped = changeovers.groupby("line")["setup_hours"].mean().to_dict()
    return {str(k): float(v) for k, v in grouped.items()}


def _is_frozen(row: pd.Series, frozen: pd.DataFrame) -> bool:
    if frozen.empty or "scope" not in frozen.columns:
        return False
    week = str(row.get("week"))
    sku = str(row.get("sku"))
    line = str(row.get("line"))

    for _, frow in frozen.iterrows():
        if not bool(frow.get("is_frozen", False)):
            continue
        scope = str(frow.get("scope", "")).upper()
        if scope == "WEEK" and str(frow.get("week")) == week:
            return True
        if scope == "SKU_WEEK" and str(frow.get("week")) == week and str(frow.get("sku")) == sku:
            return True
        if scope == "LINE_WEEK" and str(frow.get("week")) == week and str(frow.get("line")) == line:
            return True
    return False


def _match_time_window(row: pd.Series, time_windows: pd.DataFrame, setup_skus: pd.DataFrame) -> bool:
    if time_windows.empty:
        return True
    week = str(row.get("week"))
    sku = str(row.get("sku"))
    line = str(row.get("line"))
    family = None
    campaign = None
    if not setup_skus.empty and "sku" in setup_skus.columns:
        match = setup_skus[setup_skus["sku"].astype(str) == sku]
        if not match.empty:
            family = match.iloc[0].get("family")
            campaign = match.iloc[0].get("campaign_group")
    for tw in time_windows.to_dict(orient="records"):
        scope = str(tw.get("scope", "")).upper()
        target = str(tw.get("sku_or_family", ""))
        line_match = str(tw.get("line", ""))
        if line_match and line_match != line:
            continue
        if scope == "SKU" and target != sku:
            continue
        if scope == "FAMILY" and (family is None or target != str(family)):
            continue
        if scope == "CAMPAIGN_GROUP" and (campaign is None or target != str(campaign)):
            continue
        if _week_in_range(week, tw.get("allowed_from_week"), tw.get("allowed_to_week")):
            return True
        return False
    return True


def _build_baseline_plan(
    demand: pd.DataFrame,
    setup_lines: pd.DataFrame,
    setup_rates: pd.DataFrame,
) -> pd.DataFrame:
    if demand.empty:
        return pd.DataFrame(columns=["week", "sku", "line", "qty"])

    demand = demand.copy()
    demand["sku"] = demand["sku"].astype(str)
    demand["week"] = demand["week"].astype(str)

    line_default = "LINE-1"
    if not setup_lines.empty and "line" in setup_lines.columns:
        line_default = str(setup_lines.iloc[0].get("line"))

    sku_primary_line = {}
    if not setup_rates.empty and {"sku", "line", "rate_per_hour"}.issubset(setup_rates.columns):
        for sku, group in setup_rates.groupby("sku"):
            best = group.sort_values(by="rate_per_hour", ascending=False).iloc[0]
            sku_primary_line[str(sku)] = str(best.get("line"))

    demand["line"] = demand["sku"].map(lambda s: sku_primary_line.get(str(s), line_default))
    demand = demand.rename(columns={"qty": "qty"})
    return demand[["week", "sku", "line", "qty"]]


def compute_plan(setup_files: Dict[str, Dict[str, Any]], run_files: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    setup_skus = _get_df(setup_files, "setup_skus")
    setup_lines = _get_df(setup_files, "setup_lines")
    setup_rates = _get_df(setup_files, "setup_rates")
    setup_bom = _get_df(setup_files, "setup_bom")
    changeovers = _get_df(setup_files, "setup_changeovers")
    campaign_rules = _get_df(setup_files, "setup_campaign_rules")
    time_windows = _get_df(setup_files, "setup_time_windows")
    shared_resources = _get_df(setup_files, "setup_shared_resources")
    resource_usage = _get_df(setup_files, "setup_resource_usage")
    parameters = _get_df(setup_files, "setup_parameters")
    frozen = _get_df(setup_files, "setup_frozen")

    run_demand = _get_df(run_files, "run_demand")
    run_inventory = _get_df(run_files, "run_inventory")
    run_inbound = _get_df(run_files, "run_inbound")
    production_plan = _get_df(run_files, "run_production_plan")

    actions: List[Dict[str, Any]] = []
    constraints: List[Dict[str, Any]] = []

    if setup_rates.empty or setup_lines.empty:
        return {
            "kpis": {
                "infeasible_count": 0,
                "capacity_overload_hours": 0,
                "material_deficits": 0,
                "setup_clean_loss": 0,
            },
            "constraints": [
                {
                    "type": "missing_setup",
                    "message": "Upload setup_lines and setup_rates to compute feasibility.",
                }
            ],
            "actions": [],
        }

    if production_plan.empty:
        production_plan = _build_baseline_plan(run_demand, setup_lines, setup_rates)

    production_plan = production_plan.fillna("")

    rates_keyed = _map_lookup(setup_rates, ["sku", "line"], "rate_per_hour")
    family_by_sku = _map_lookup(setup_skus, ["sku"], "family")
    campaign_by_sku = _map_lookup(setup_skus, ["sku"], "campaign_group")

    avg_setup = _avg_setup_by_line(changeovers)

    capacity_overload_total = 0.0
    setup_clean_loss_total = 0.0
    infeasible = 0
    material_deficits = 0

    # Precompute resource usage per sku
    sku_resource_usage = {}
    if not resource_usage.empty and {"sku", "resource"}.issubset(resource_usage.columns):
        for _, row in resource_usage.iterrows():
            sku = str(row.get("sku"))
            sku_resource_usage.setdefault(sku, []).append(row)

    resource_capacity = {}
    if not shared_resources.empty and {"resource", "week"}.issubset(shared_resources.columns):
        for _, row in shared_resources.iterrows():
            resource = str(row.get("resource"))
            week = str(row.get("week"))
            resource_capacity[(resource, week)] = _safe_float(row.get("available_hours"), 0.0)

    week_list = sorted({str(w) for w in production_plan["week"]}, key=_week_sort_key)

    # Capacity map by week/line using defaults
    cap_keyed = {}
    if not setup_lines.empty and "line" in setup_lines.columns:
        for _, row in setup_lines.iterrows():
            line = str(row.get("line"))
            default_hours = _safe_float(row.get("default_available_hours_per_week"), 0.0)
            for week in week_list:
                cap_keyed[(week, line)] = default_hours

    # Material availability per component per week
    component_available: Dict[str, Dict[str, float]] = {}
    if not setup_bom.empty and not production_plan.empty:
        on_hand = {}
        if not run_inventory.empty and "sku" in run_inventory.columns:
            for _, row in run_inventory.iterrows():
                sku = str(row.get("sku"))
                on_hand[sku] = on_hand.get(sku, 0.0) + _safe_float(row.get("on_hand_qty"), 0.0)
        inbound_map: Dict[Tuple[str, str], float] = {}
        if not run_inbound.empty and {"sku", "week"}.issubset(run_inbound.columns):
            for _, row in run_inbound.iterrows():
                sku = str(row.get("sku"))
                week = str(row.get("week"))
                inbound_map[(sku, week)] = inbound_map.get((sku, week), 0.0) + _safe_float(row.get("qty"), 0.0)

        for component in setup_bom["component_sku"].dropna().astype(str).unique().tolist():
            available = on_hand.get(component, 0.0)
            component_available[component] = {}
            for week in week_list:
                available += inbound_map.get((component, week), 0.0)
                component_available[component][week] = available

    # Campaign demand for MUST_RUN_TOGETHER
    demand_by_campaign: Dict[str, Dict[str, float]] = {}
    if not run_demand.empty and "sku" in run_demand.columns and "week" in run_demand.columns:
        for _, row in run_demand.iterrows():
            sku = str(row.get("sku"))
            week = str(row.get("week"))
            qty = _safe_float(row.get("qty"), 0.0)
            campaign = str(campaign_by_sku.get((sku,), ""))
            if not campaign:
                continue
            demand_by_campaign.setdefault(campaign, {})[week] = demand_by_campaign.get(campaign, {}).get(week, 0.0) + qty

    # Precompute line/week groups for setup and capacity
    grouped = production_plan.groupby(["week", "line"], dropna=False)
    setup_hours_by_line_week: Dict[Tuple[str, str], float] = {}
    processing_hours_by_line_week: Dict[Tuple[str, str], float] = {}

    for (week, line), grp in grouped:
        families = []
        for sku in grp["sku"].astype(str).tolist():
            family = family_by_sku.get((sku,), None)
            if family:
                families.append(str(family))
        unique_families = list(dict.fromkeys(families))
        transitions = max(len(unique_families) - 1, 0)
        avg = avg_setup.get(str(line), 0.5)
        setup_hours = transitions * avg
        setup_hours_by_line_week[(str(week), str(line))] = setup_hours
        setup_clean_loss_total += setup_hours

        processing_total = 0.0
        for _, row in grp.iterrows():
            sku = str(row.get("sku"))
            qty = _safe_float(row.get("qty"), 0.0)
            rate = _safe_float(rates_keyed.get((sku, str(line)), 1.0), 1.0)
            processing_total += qty / rate if rate else qty
        processing_hours_by_line_week[(str(week), str(line))] = processing_total

    # Shared resource loads by week
    resource_load: Dict[Tuple[str, str], float] = {}
    for _, row in production_plan.iterrows():
        week = str(row.get("week"))
        sku = str(row.get("sku"))
        qty = _safe_float(row.get("qty"), 0.0)
        for usage in sku_resource_usage.get(sku, []):
            resource = str(usage.get("resource"))
            hours_per_unit = _safe_float(usage.get("hours_per_unit"), 0.0)
            hours_per_batch = _safe_float(usage.get("hours_per_batch"), 0.0)
            batch_size = _safe_float(usage.get("batch_size"), 0.0)
            units = qty
            batches = units / batch_size if batch_size else 0.0
            total = units * hours_per_unit + batches * hours_per_batch
            resource_load[(resource, week)] = resource_load.get((resource, week), 0.0) + total

    resource_overload = {
        key: load - resource_capacity.get(key, 0.0)
        for key, load in resource_load.items()
        if load > resource_capacity.get(key, 0.0)
    }

    # Campaign rule aggregations
    campaign_agg: Dict[Tuple[str, str], Dict[str, float]] = {}
    for _, row in production_plan.iterrows():
        week = str(row.get("week"))
        line = str(row.get("line"))
        sku = str(row.get("sku"))
        qty = _safe_float(row.get("qty"), 0.0)
        campaign = str(campaign_by_sku.get((sku,), ""))
        if not campaign:
            continue
        rate = _safe_float(rates_keyed.get((sku, line), 1.0), 1.0)
        hours = qty / rate if rate else qty
        key = (campaign, week)
        campaign_agg.setdefault(key, {"qty": 0.0, "hours": 0.0})
        campaign_agg[key]["qty"] += qty
        campaign_agg[key]["hours"] += hours

    for _, row in production_plan.iterrows():
        week = str(row.get("week"))
        sku = str(row.get("sku"))
        line = str(row.get("line"))
        qty = _safe_float(row.get("qty"), 0.0)

        rate = _safe_float(rates_keyed.get((sku, line), 1.0), 1.0)
        processing_hours = qty / rate if rate else qty

        line_week = (week, line)
        setup_hours = setup_hours_by_line_week.get(line_week, 0.0)
        total_processing = processing_hours_by_line_week.get(line_week, processing_hours)
        available = _safe_float(cap_keyed.get(line_week, processing_hours + setup_hours), processing_hours + setup_hours)
        required_total = total_processing + setup_hours
        deficit_hours = max(required_total - available, 0.0)

        deficit_share = 0.0
        if deficit_hours > 0 and total_processing > 0:
            deficit_share = deficit_hours * (processing_hours / total_processing)

        row_constraints = []

        if deficit_hours > 0:
            row_constraints.append("Capacity overload")
            capacity_overload_total += deficit_share

        if not _match_time_window(row, time_windows, setup_skus):
            row_constraints.append("Time window")

        if _is_frozen(row, frozen):
            row_constraints.append("Frozen")

        if not setup_bom.empty:
            components = setup_bom[setup_bom["fg_sku"].astype(str) == sku]
            for _, comp in components.iterrows():
                component = str(comp.get("component_sku"))
                usage = _safe_float(comp.get("usage_per_fg"), 0.0)
                need = qty * usage
                available_comp = component_available.get(component, {}).get(week, 0.0)
                if available_comp - need < 0:
                    row_constraints.append("Material deficit")
                    material_deficits += 1
                    break

        if resource_overload:
            for usage in sku_resource_usage.get(sku, []):
                resource = str(usage.get("resource"))
                if (resource, week) in resource_overload:
                    row_constraints.append("Shared resource overload")
                    break

        campaign = str(campaign_by_sku.get((sku,), ""))
        for _, rule in campaign_rules.iterrows() if not campaign_rules.empty else []:
            rule_campaign = str(rule.get("campaign_group", ""))
            if rule_campaign and rule_campaign != campaign:
                continue
            rule_line = str(rule.get("line", ""))
            if rule_line and rule_line != line:
                continue
            if not _week_in_range(week, rule.get("valid_from_week"), rule.get("valid_to_week")):
                continue
            rule_type = str(rule.get("rule_type", "")).upper()
            value = _safe_float(rule.get("value"), 0.0)
            agg = campaign_agg.get((campaign, week), {"qty": 0.0, "hours": 0.0})
            if rule_type == "MIN_CAMPAIGN_HOURS" and agg["hours"] < value:
                row_constraints.append("Campaign minimum")
            if rule_type == "MIN_CAMPAIGN_QTY" and agg["qty"] < value:
                row_constraints.append("Campaign minimum")
            if rule_type == "MAX_FREQUENCY_WEEKS":
                lookback = int(value) if value else 0
                if lookback:
                    recent = [w for (c, w) in campaign_agg.keys() if c == campaign]
                    recent_sorted = sorted(recent, key=_week_sort_key)
                    idx = recent_sorted.index(week) if week in recent_sorted else -1
                    if idx > 0:
                        prev_week = recent_sorted[idx - 1]
                        if _parse_week(prev_week) and _parse_week(week):
                            diff = _parse_week(week).week - _parse_week(prev_week).week
                            if diff < lookback:
                                row_constraints.append("Campaign frequency")
            if rule_type == "MUST_RUN_TOGETHER":
                if campaign and demand_by_campaign.get(campaign):
                    row_constraints.append("Campaign must-run")

        if not parameters.empty and "sku" in parameters.columns:
            match = parameters[parameters["sku"].astype(str) == sku]
            if not match.empty:
                moq = _safe_float(match.iloc[0].get("moq_qty"), 0.0)
                pack = _safe_float(match.iloc[0].get("pack_size"), 0.0)
                if moq and qty < moq:
                    row_constraints.append("MOQ")
                if pack and qty % pack != 0:
                    row_constraints.append("Pack rounding")

        priority = [
            "Frozen",
            "Time window",
            "Material deficit",
            "Capacity overload",
            "Shared resource overload",
            "Campaign minimum",
            "Campaign frequency",
            "Campaign must-run",
            "MOQ",
            "Pack rounding",
        ]
        primary_constraint = "None"
        for item in priority:
            if item in row_constraints:
                primary_constraint = item
                break

        status = "OK"
        if primary_constraint in {"Frozen", "Time window", "Material deficit", "Capacity overload", "Shared resource overload"}:
            status = "INFEASIBLE"
        elif primary_constraint != "None":
            status = "RISK"

        if status == "INFEASIBLE":
            infeasible += 1

        earliest_week = None
        if primary_constraint == "Material deficit" and not setup_bom.empty:
            components = setup_bom[setup_bom["fg_sku"].astype(str) == sku]
            if not components.empty:
                for _, comp in components.iterrows():
                    component = str(comp.get("component_sku"))
                    usage = _safe_float(comp.get("usage_per_fg"), 0.0)
                    for future_week in week_list:
                        available = component_available.get(component, {}).get(future_week, 0.0)
                        if available - qty * usage >= 0:
                            earliest_week = future_week
                            break
                    if earliest_week:
                        break

        if primary_constraint == "Capacity overload":
            for future_week in week_list:
                avail = _safe_float(cap_keyed.get((future_week, line), 0.0), 0.0)
                if avail >= processing_hours:
                    earliest_week = future_week
                    break

        recommended_fix = "OK"
        if primary_constraint == "Capacity overload":
            recommended_fix = "A: Move to next available week"
        elif primary_constraint == "Material deficit":
            recommended_fix = "B: Pull inbound or reduce qty"
        elif primary_constraint == "Shared resource overload":
            recommended_fix = "C: Shift to alternative resource"
        elif primary_constraint == "Frozen":
            recommended_fix = "Frozen: cannot move"
        elif primary_constraint == "MOQ":
            recommended_fix = "Adjust to MOQ"
        elif primary_constraint == "Pack rounding":
            recommended_fix = "Round to pack size"
        elif primary_constraint == "Time window":
            recommended_fix = "Move inside allowed window"
        elif primary_constraint.startswith("Campaign"):
            recommended_fix = "Align with campaign rules"

        actions.append({
            "week": week,
            "line": line,
            "sku": sku,
            "qty": qty,
            "status": status,
            "primary_constraint": primary_constraint,
            "deficit": f"{max(deficit_share, 0):.2f} h" if primary_constraint == "Capacity overload" else "-",
            "earliest_feasible_week": earliest_week,
            "recommended_fix": recommended_fix,
        })

        for constraint in row_constraints:
            constraints.append({
                "type": constraint,
                "week": week,
                "line": line,
                "sku": sku,
            })

    return {
        "kpis": {
            "infeasible_count": infeasible,
            "capacity_overload_hours": round(capacity_overload_total, 2),
            "material_deficits": material_deficits,
            "setup_clean_loss": round(setup_clean_loss_total, 2),
        },
        "constraints": constraints,
        "actions": actions,
    }

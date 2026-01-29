import math
from typing import Dict, List, Literal, Tuple

from app.models.schemas import IssueItem

Mode = Literal["executive", "audit"]

POINTS_BY_SEVERITY = {"low": 6, "medium": 22, "high": 48}
BONUS = {"contradiction_extra": 15, "missing_extra_per_item_after_first": 8}
SCALE = {"audit": 40, "executive": 50}
FLOORS = {
    "audit": {"high_min": 61, "contradiction_min": 75},
    "executive": {"high_min": 55, "contradiction_min": 65},
}
LOW_ONLY_CAP = 30


def validate_issue(issue: IssueItem) -> None:
    if issue.type != "missing_anchor" and issue.missing:
        raise ValueError("missing must be [] unless type is missing_anchor.")


def normalize_issues(issues: List[IssueItem]) -> List[IssueItem]:
    unique: Dict[str, IssueItem] = {}
    for item in issues:
        validate_issue(item)
        key = f"{item.type}|{item.severity}|{item.location}"
        if key not in unique:
            unique[key] = item

    deduped = list(unique.values())
    out: List[IssueItem] = []
    seen = set()
    for item in deduped:
        bucket = item.claim_id or item.location
        key = f"{bucket}|{item.type}"
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def points_for_issue(issue: IssueItem) -> int:
    points = POINTS_BY_SEVERITY[issue.severity]
    if issue.type == "missing_anchor":
        missing_count = len(issue.missing or [])
        if missing_count > 1:
            points += (missing_count - 1) * BONUS["missing_extra_per_item_after_first"]
    if issue.type == "contradiction":
        points += BONUS["contradiction_extra"]
    return points


def score_from_raw(raw: int, mode: Mode) -> int:
    scale = SCALE[mode]
    score = 100 * (1 - math.exp(-raw / scale))
    return int(round(score))


def apply_hard_rules(score_base: int, counts: Dict[str, int], mode: Mode) -> Tuple[int, Dict[str, bool]]:
    score = score_base
    applied = {"low_only_cap": False, "high_floor": False, "contradiction_floor": False}

    if counts["high"] == 0 and counts["medium"] == 0 and counts["low"] > 0:
        if score > LOW_ONLY_CAP:
            score = LOW_ONLY_CAP
            applied["low_only_cap"] = True

    if counts["contradiction"] > 0:
        floor = FLOORS[mode]["contradiction_min"]
        if score < floor:
            score = floor
            applied["contradiction_floor"] = True
    elif counts["high"] > 0:
        floor = FLOORS[mode]["high_min"]
        if score < floor:
            score = floor
            applied["high_floor"] = True

    if counts["high"] + counts["medium"] + counts["low"] + counts["contradiction"] == 0:
        score = 0

    return score, applied


def label_from(score: int, counts: Dict[str, int]) -> str:
    if counts["contradiction"] > 0 or counts["high"] > 0:
        return "RISKY"
    if score >= 61:
        return "RISKY"
    if counts["medium"] > 0 or score >= 31:
        return "QUESTIONABLE"
    return "SOLID"


def rank_issues_by_impact(issues: List[IssueItem], total_raw: int, mode: Mode) -> List[IssueItem]:
    total_score = score_from_raw(total_raw, mode)
    sev_rank = {"high": 3, "medium": 2, "low": 1}

    def impact(item: IssueItem) -> int:
        points = points_for_issue(item)
        score_without = score_from_raw(max(0, total_raw - points), mode)
        return total_score - score_without

    def sort_key(item: IssueItem):
        miss_count = len(item.missing) if item.type == "missing_anchor" else 0
        return (
            -impact(item),
            -sev_rank[item.severity],
            -miss_count,
            0 if item.type == "contradiction" else 1,
        )

    return sorted(issues, key=sort_key)


def impact_for_issue(issue: IssueItem, total_raw: int, mode: Mode) -> int:
    total_score = score_from_raw(total_raw, mode)
    points = points_for_issue(issue)
    score_without = score_from_raw(max(0, total_raw - points), mode)
    return total_score - score_without


def compute_result(raw_issues: List[IssueItem], mode: Mode):
    issues = normalize_issues(raw_issues)
    counts = {
        "high": len([i for i in issues if i.severity == "high"]),
        "medium": len([i for i in issues if i.severity == "medium"]),
        "low": len([i for i in issues if i.severity == "low"]),
        "contradiction": len([i for i in issues if i.type == "contradiction"]),
    }
    raw_points = sum(points_for_issue(issue) for issue in issues)
    score_base = score_from_raw(raw_points, mode)
    score, applied = apply_hard_rules(score_base, counts, mode)
    label = label_from(score, counts)
    ranked = rank_issues_by_impact(issues, raw_points, mode)
    top_issues = [
        {
            "type": issue.type,
            "severity": issue.severity,
            "location": issue.location,
            "impact": impact_for_issue(issue, raw_points, mode),
        }
        for issue in ranked[:3]
    ]

    return {
        "mode": mode,
        "score": score,
        "label": label,
        "counts": {"high": counts["high"], "medium": counts["medium"], "low": counts["low"]},
        "raw_points": raw_points,
        "score_base": score_base,
        "hard_rules": applied,
        "top_issues": top_issues,
        "issues": ranked,
        "summary": {"high": counts["high"], "medium": counts["medium"], "low": counts["low"]},
    }

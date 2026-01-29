from app.models.schemas import IssueItem
from app.services.scoring import compute_result


def test_no_issues_score_zero():
    result = compute_result([], "audit")
    assert result["score"] == 0
    assert result["label"] == "SOLID"


def test_single_low_capped():
    one_low = [
        IssueItem(
            type="vague_language",
            severity="low",
            location="x",
            missing=[],
            why="",
            fix="",
        )
    ]
    result = compute_result(one_low, "audit")
    assert result["score"] <= 30
    assert result["label"] == "SOLID"


def test_any_high_is_risky():
    one_high = [
        IssueItem(
            type="missing_anchor",
            severity="high",
            location="x",
            missing=["metric", "baseline"],
            why="",
            fix="",
        )
    ]
    result = compute_result(one_high, "audit")
    assert result["label"] == "RISKY"
    assert result["score"] >= 61


def test_contradiction_floor():
    contr = [
        IssueItem(
            type="contradiction",
            severity="high",
            location="a || b",
            missing=[],
            why="",
            fix="",
        )
    ]
    result = compute_result(contr, "audit")
    assert result["score"] >= 75


def test_monotonicity():
    one_low = [
        IssueItem(
            type="vague_language",
            severity="low",
            location="x",
            missing=[],
            why="",
            fix="",
        )
    ]
    one_high = [
        IssueItem(
            type="missing_anchor",
            severity="high",
            location="x",
            missing=["metric", "baseline"],
            why="",
            fix="",
        )
    ]
    r1 = compute_result(one_low, "audit")["score"]
    r2 = compute_result(one_low + one_high, "audit")["score"]
    assert r2 >= r1

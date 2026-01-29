from app.services.evidence import has_evidence_anchor, normalize, strip_missing_for_executive
from app.models.schemas import IssueItem


def test_has_evidence_anchor_true():
    text = "viz PowerBI dashboard Service KPIs, W05, aktualizace 2026-02-02"
    assert has_evidence_anchor(text) is True


def test_has_evidence_anchor_false_without_time():
    text = "viz PowerBI dashboard Service KPIs"
    assert has_evidence_anchor(text) is False


def test_has_evidence_anchor_false_without_source():
    text = "týden W05 2026-02-02"
    assert has_evidence_anchor(text) is False


def test_executive_strips_metric_when_anchor_present():
    issue = IssueItem(
        type="missing_anchor",
        severity="medium",
        location="viz PowerBI dashboard Service KPIs, W05, aktualizace 2026-02-02",
        missing=["metric", "time_period", "baseline"],
        why="",
        fix="",
    )
    updated = strip_missing_for_executive(issue, issue.location)
    assert "metric" not in updated.missing
    assert "time_period" not in updated.missing
    assert "baseline" in updated.missing


def test_normalize_removes_diacritics():
    assert normalize("Březen 2026") == "brezen 2026"


def test_has_evidence_anchor_url_and_date():
    text = "see https://example.com/report, 2026-02-02"
    assert has_evidence_anchor(text) is True


def test_has_evidence_anchor_custom_keyword():
    text = "viz OTIF wiki, 01/2026"
    assert has_evidence_anchor(text, custom_keywords=["otif wiki"]) is True

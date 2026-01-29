import json
import re
import unicodedata
from typing import Iterable, List, Optional

from app.config import settings

DEFAULT_SOURCE_KEYWORDS = [
    "dashboard",
    "report",
    "doc",
    "document",
    "spec",
    "specification",
    "prd",
    "wiki",
    "notes",
    "meeting notes",
    "minutes",
    "email",
    "slack",
    "teams",
    "chat",
    "link",
    "url",
    "powerbi",
    "tableau",
    "looker",
    "datastudio",
    "google sheets",
    "spreadsheet",
    "confluence",
    "jira",
    "github",
    "gitlab",
    "servicenow",
    "zapis",
    "zapisy",
    "porada",
    "poznamky",
    "dokument",
]

DEFAULT_SOURCE_ID_PATTERNS = [
    r"\b[A-Z][A-Z0-9]{1,9}-\d{1,7}\b",
    r"\bINC\d{3,10}\b",
    r"\bREQ\d{3,10}\b",
    r"\bPR\s?#\d{1,7}\b",
    r"\b#\d{1,7}\b",
    r"\bhttps?://\S+\b",
]

MONTHS_EN = r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
MONTHS_CZ = r"(leden|unor|brezen|duben|kveten|cerven|cervenec|srpen|zari|rijen|listopad|prosinec)"

DEFAULT_TIME_PATTERNS = [
    r"\b\d{4}-\d{2}-\d{2}\b",
    r"\b\d{4}-\d{2}\b",
    r"\b\d{2}\.\d{2}\.\d{4}\b",
    r"\b\d{1,2}/\d{1,2}/\d{4}\b",
    r"\bW\d{1,2}\b|\bWK\d{1,2}\b",
    r"\bweek\s+\d{1,2}\b",
    r"\bQ[1-4]\s*\d{4}\b|\b\d{4}\s*Q[1-4]\b",
    rf"\b{MONTHS_EN}\s+\d{{4}}\b",
    rf"\b{MONTHS_CZ}\s+\d{{4}}\b",
]


def normalize(text: str) -> str:
    lowered = text.lower()
    lowered = unicodedata.normalize("NFKD", lowered)
    lowered = "".join(ch for ch in lowered if not unicodedata.combining(ch))
    lowered = re.sub(r"\s+", " ", lowered).strip()
    return lowered


def _load_json_list(value: str) -> List[str]:
    if not value:
        return []
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError("Invalid JSON for evidence config.") from exc
    if not isinstance(parsed, list) or not all(isinstance(item, str) for item in parsed):
        raise ValueError("Evidence config must be a JSON list of strings.")
    return parsed


def _compile_keywords(keywords: Iterable[str]) -> List[re.Pattern]:
    patterns = []
    for keyword in keywords:
        escaped = re.escape(keyword)
        patterns.append(re.compile(rf"\b{escaped}\b", re.IGNORECASE))
    return patterns


def _compile_patterns(patterns: Iterable[str]) -> List[re.Pattern]:
    return [re.compile(pattern, re.IGNORECASE) for pattern in patterns]


def _source_regexes(custom_keywords: Optional[List[str]] = None) -> List[re.Pattern]:
    configured = _load_json_list(settings.evidence_source_keywords)
    keywords = list(DEFAULT_SOURCE_KEYWORDS) + configured + (custom_keywords or [])
    return _compile_keywords(keywords)


def _source_id_regexes() -> List[re.Pattern]:
    configured = _load_json_list(settings.evidence_source_id_patterns)
    patterns = list(DEFAULT_SOURCE_ID_PATTERNS) + configured
    return _compile_patterns(patterns)


def _time_regexes() -> List[re.Pattern]:
    configured = _load_json_list(settings.evidence_time_patterns)
    patterns = list(DEFAULT_TIME_PATTERNS) + configured
    return _compile_patterns(patterns)


def has_source(text: str, custom_keywords: Optional[List[str]] = None) -> bool:
    return any(rx.search(text) for rx in _source_regexes(custom_keywords)) or any(
        rx.search(text) for rx in _source_id_regexes()
    )


def has_time(text: str) -> bool:
    return any(rx.search(text) for rx in _time_regexes())


def has_evidence_anchor(text: str, custom_keywords: Optional[List[str]] = None) -> bool:
    normalized = normalize(text)
    normalized_custom = [normalize(k) for k in custom_keywords] if custom_keywords else None
    return has_source(normalized, normalized_custom) and has_time(normalized)


def strip_missing_for_executive(issue, text: str, custom_keywords: Optional[List[str]] = None):
    if issue.type != "missing_anchor":
        return issue
    if not has_evidence_anchor(text, custom_keywords):
        return issue
    issue.missing = [m for m in issue.missing if m not in ("metric", "time_period")]
    return issue

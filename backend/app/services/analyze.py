import re
from typing import List, Tuple

from app.config import settings
from app.models.schemas import AnalyzeTextRequest, AnalyzeTextResponse, IssueItem
from app.services.openai_analyze import analyze_text_with_openai
from app.services.evidence import strip_missing_for_executive
from app.services.scoring import compute_result


class TextTooLongError(ValueError):
    pass


MAX_WORDS = 8000
MIN_WORDS = 5

VAGUE_TERMS = [
    "significant",
    "significantly",
    "strong",
    "robust",
    "meaningful",
    "solid",
    "challenging",
    "limited impact",
    "material",
    "notable",
    "substantial",
    "dramatic",
    "major",
    "minor",
    "big",
    "small",
    "healthy",
    "weak",
    "positive",
    "negative",
    "stable",
    "volatile",
    "uncertain",
    "record",
    "best",
    "worst",
    "ahead of plan",
    "behind plan",
    "on track",
    "off track",
    "mostly",
    "largely",
    "somewhat",
    "several",
    "improved",
    "better",
    "optimized",
    "successful",
    "effective",
    "strategic",
    "momentum",
    "headwinds",
    "tailwinds",
]

CLAIM_TERMS = [
    "increase",
    "increased",
    "grow",
    "grew",
    "growth",
    "up",
    "decline",
    "declined",
    "decrease",
    "decreased",
    "down",
    "improve",
    "improved",
    "strong",
    "weak",
    "better",
    "worse",
    "higher",
    "lower",
    "record",
    "flat",
    "stable",
]

NON_ACTIONABLE_PHRASES = [
    "we will monitor",
    "continue to monitor",
    "monitor the situation",
    "monitoring",
    "tracking closely",
    "ongoing focus",
    "remain focused",
    "keep an eye",
    "stay focused",
    "continue to focus",
    "work to improve",
    "drive alignment",
    "keep working on",
]

TIME_PATTERN = re.compile(
    r"\b(Q[1-4]|quarter|month|year|week|day|today|yesterday|tomorrow|"
    r"last\s+(year|quarter|month|week)|this\s+(year|quarter|month|week)|"
    r"prior\s+(year|quarter|month|week)|"
    r"\d{4}|YoY|MoM|QoQ|quarter-over-quarter|year-over-year|"
    r"jan(uary)?|feb(ruary)?|mar(ch)?|apr(il)?|may|jun(e)?|jul(y)?|aug(ust)?|"
    r"sep(tember)?|oct(ober)?|nov(ember)?|dec(ember)?)\b",
    re.IGNORECASE,
)
BASELINE_PATTERN = re.compile(
    r"\b(vs\.?|versus|compared to|compared with|baseline|prior|previous|"
    r"last year|last quarter|prior period|benchmark|against)\b",
    re.IGNORECASE,
)
NUMBER_PATTERN = re.compile(r"\b\d+(\.\d+)?%?\b")

INCREASE_TERMS = re.compile(r"\b(increase|increased|grew|growth|up|higher|improved)\b", re.IGNORECASE)
DECREASE_TERMS = re.compile(r"\b(decrease|decreased|declined|down|drop|lower|weaker)\b", re.IGNORECASE)


def _is_czech_text(text: str) -> bool:
    return any(ch in text for ch in "áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ")


def _apply_tone(message: str, tone: str, language: str) -> str:
    if language == "cs":
        if tone == "polite":
            return f"Tohle může být jasnější: {message}"
        if tone == "brutal":
            return f"Tohle neobstojí: {message}"
        return message
    if tone == "polite":
        return f"This could be clearer: {message}"
    if tone == "brutal":
        return f"This won't hold up: {message}"
    return message


def _split_paragraphs(text: str, input_style: str) -> List[Tuple[str, str]]:
    paragraphs: List[Tuple[str, str]] = []
    lines = text.splitlines()
    current_heading = ""
    buffer: List[str] = []
    paragraph_index = 0

    def flush() -> None:
        nonlocal buffer, paragraph_index
        if not buffer:
            return
        paragraph = "\n".join(buffer).strip()
        buffer = []
        if not paragraph:
            return
        paragraph_index += 1
        if input_style == "structured" and current_heading:
            location = f"Section: {current_heading}"
        else:
            location = f"Paragraph {paragraph_index}"
        paragraphs.append((location, paragraph))

    for line in lines:
        stripped = line.strip()
        if input_style == "structured" and stripped.startswith("#"):
            flush()
            heading = stripped.lstrip("#").strip()
            current_heading = heading if heading else "Untitled section"
            continue
        if stripped == "":
            flush()
            continue
        buffer.append(line)
    flush()
    return paragraphs


def _split_sentences(paragraph: str) -> List[str]:
    sentences = re.split(r"(?<=[.!?])\s+", paragraph.strip())
    return [sentence.strip() for sentence in sentences if sentence.strip()]


def _detect_missing(sentence: str) -> List[str]:
    missing: List[str] = []
    has_number = bool(NUMBER_PATTERN.search(sentence))
    has_time = bool(TIME_PATTERN.search(sentence))
    has_baseline = bool(BASELINE_PATTERN.search(sentence))
    if not has_number:
        missing.append("metric")
    if not has_time:
        missing.append("time_period")
    if not has_baseline:
        missing.append("baseline")
    return missing


def _is_non_actionable(sentence: str) -> bool:
    lowered = sentence.lower()
    return any(phrase in lowered for phrase in NON_ACTIONABLE_PHRASES)


def _flag_sections_locally(payload: AnalyzeTextRequest, sections: List[Tuple[str, str]]) -> List[IssueItem]:
    language = "cs" if _is_czech_text(payload.text) else "en"
    issues: List[IssueItem] = []
    for location, paragraph in sections:
        sentences = _split_sentences(paragraph)
        paragraph_lower = paragraph.lower()
        has_increase = bool(INCREASE_TERMS.search(paragraph_lower))
        has_decrease = bool(DECREASE_TERMS.search(paragraph_lower))

        if has_increase and has_decrease:
            reason = _apply_tone("Conflicting direction within the same section.", payload.tone, language)
            issues.append(
                IssueItem(
                    type="contradiction",
                    severity="high",
                    location=sentences[0] if sentences else paragraph.strip(),
                    missing=[],
                    why=reason,
                    fix="Separate the trends and specify time periods for each direction.",
                )
            )

        for sentence in sentences:
            lowered = sentence.lower()
            has_vague = any(term in lowered for term in VAGUE_TERMS)
            has_claim = any(term in lowered for term in CLAIM_TERMS)

            if _is_non_actionable(sentence):
                reason = _apply_tone("Non-actionable conclusion with no concrete next step.", payload.tone, language)
                issues.append(
                    IssueItem(
                        type="non_actionable",
                        severity="medium",
                        location=sentence,
                        missing=[],
                        why=reason,
                        fix="Replace with a specific action, owner, and deadline.",
                    )
                )
                continue

            if not has_vague and not has_claim:
                continue

            missing = _detect_missing(sentence) if (has_vague or has_claim) else []
            if has_claim and not missing and not has_vague:
                continue

            severity = "low"
            if missing:
                if len(missing) >= 2:
                    severity = "high"
                else:
                    severity = "medium"
                reason = _apply_tone(
                    "Vague claim without the missing context: " + ", ".join(missing) + ".",
                    payload.tone,
                    language,
                )
            else:
                reason = _apply_tone("Vague language that invites follow-up questions.", payload.tone, language)

            if language == "cs":
                fix = (
                    "Doplň chybějící kontext (" + ", ".join(missing) + ")."
                    if missing
                    else "Upřesni vágní formulaci."
                )
            else:
                fix = "Add the missing context (" + ", ".join(missing) + ")." if missing else "Clarify the vague phrasing."

            issues.append(
                IssueItem(
                    type="missing_anchor" if missing else "vague_language",
                    severity=severity,
                    location=sentence,
                    missing=missing if missing else [],
                    why=reason,
                    fix=fix,
                )
            )
    return issues


def analyze_text(payload: AnalyzeTextRequest) -> AnalyzeTextResponse:
    text = payload.text.strip()
    words = re.findall(r"\S+", text)
    if not text or len(words) < MIN_WORDS:
        raise ValueError("Text is too short to analyze.")
    if len(words) > MAX_WORDS:
        raise TextTooLongError("Text exceeds the maximum length.")

    sections = _split_paragraphs(text, payload.input_style)
    if settings.openai_api_key:
        issues = analyze_text_with_openai(payload, sections)
        if not issues:
            issues = _flag_sections_locally(payload, sections)
    else:
        issues = _flag_sections_locally(payload, sections)

    if payload.mode == "executive":
        issues = [
            strip_missing_for_executive(issue, issue.location, payload.evidence_keywords) for issue in issues
        ]

    result = compute_result(issues, payload.mode)
    return AnalyzeTextResponse(**result)

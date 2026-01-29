import json
import re
import unicodedata
from typing import List, Tuple

from openai import OpenAI

from app.config import settings
from app.models.schemas import AnalyzeTextRequest, IssueItem

CREATIVE_HINTS = re.compile(
    r"\b(background|video|palette|resolution|fps|parallax|opacity|blur|noise|grain|negative prompt|4k|2160)\b",
    re.IGNORECASE,
)
SPEC_HINTS = re.compile(r"(\bmax\b|<=|>=|\bforbidden\b|\ballowed\b|\bno\s+text\b)", re.IGNORECASE)
RULES_HINTS = re.compile(
    r"\b(ROLE:|HARD LIMITS|OUTPUT|SEVERITY|schema|json schema|A sentence is a CLAIM|ALLOWED ISSUE TYPES)\b",
    re.IGNORECASE,
)
KPI_HINTS = re.compile(r"\b(kpi|metric|%|percentage|trend|yoy|qoq|mom)\b", re.IGNORECASE)
PLAN_HINTS = re.compile(r"\b(roadmap|milestone|deliverable|owner|timeline|by\s+\d{4})\b", re.IGNORECASE)
RISK_HINTS = re.compile(r"\b(risk|mitigation|issue|blocked|at risk)\b", re.IGNORECASE)
STATUS_HINTS = re.compile(r"\b(on track|under control|stable|improved|progress)\b", re.IGNORECASE)


def _normalize(text: str) -> str:
    lowered = text.lower()
    lowered = unicodedata.normalize("NFKD", lowered)
    lowered = "".join(ch for ch in lowered if not unicodedata.combining(ch))
    return lowered


def classify_document_type_local(text: str, mode: str) -> dict:
    normalized = _normalize(text or "")
    if RULES_HINTS.search(normalized):
        return {"document_type": "RULES_TEXT", "language": _infer_language(normalized)}
    if CREATIVE_HINTS.search(normalized) or SPEC_HINTS.search(normalized):
        return {"document_type": "CREATIVE_SPEC", "language": _infer_language(normalized)}
    if KPI_HINTS.search(normalized):
        return {"document_type": "KPI_REPORT", "language": _infer_language(normalized)}
    if PLAN_HINTS.search(normalized):
        return {"document_type": "PROJECT_PLAN", "language": _infer_language(normalized)}
    if RISK_HINTS.search(normalized):
        return {"document_type": "RISK_UPDATE", "language": _infer_language(normalized)}
    if STATUS_HINTS.search(normalized):
        return {"document_type": "BUSINESS_STATUS", "language": _infer_language(normalized)}
    return {"document_type": "OTHER", "language": _infer_language(normalized)}


def _infer_language(text: str) -> str:
    if any(ch in text for ch in "áčďéěíňóřšťúůýž"):
        return "cs"
    return "en"


def build_classifier_prompt() -> str:
    return (
        "ROLE: Document Type Classifier\n"
        "You will receive ONE plain text string.\n"
        "Classify it into exactly one DOCUMENT_TYPE and detect language.\n"
        "DOCUMENT_TYPE must be one of:\n"
        "- BUSINESS_STATUS\n"
        "- KPI_REPORT\n"
        "- PROJECT_PLAN\n"
        "- RISK_UPDATE\n"
        "- CREATIVE_SPEC\n"
        "- RULES_TEXT\n"
        "- OTHER\n"
        "LANGUAGE must be one of: cs | en | mixed | other.\n"
        "RULES:\n"
        "- CREATIVE_SPEC if creative prompt or design/engineering spec (background video, palette, resolution, fps, motion, negative prompt, allowed/forbidden constraints, numeric limits).\n"
        "- RULES_TEXT if it defines rules/schemas/instructions for a checker or model (ROLE:, HARD LIMITS:, OUTPUT JSON, SEVERITY, schema/keys).\n"
        "- BUSINESS_STATUS for general status updates (on track, under control, progress).\n"
        "- KPI_REPORT for metrics/values/trends.\n"
        "- PROJECT_PLAN for steps, owners, timelines, deliverables.\n"
        "- RISK_UPDATE for risks, mitigations, issues.\n"
        "- OTHER otherwise.\n"
    )


def classify_document_type(client: OpenAI, text: str, mode: str) -> dict:
    schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "document_type": {
                "type": "string",
                "enum": [
                    "BUSINESS_STATUS",
                    "KPI_REPORT",
                    "PROJECT_PLAN",
                    "RISK_UPDATE",
                    "CREATIVE_SPEC",
                    "RULES_TEXT",
                    "OTHER",
                ],
            },
            "language": {"type": "string", "enum": ["cs", "en", "mixed", "other"]},
        },
        "required": ["document_type", "language"],
    }
    response = client.responses.create(
        model=settings.openai_model,
        instructions=build_classifier_prompt(),
        input=text,
        text={"format": {"type": "json_schema", "name": "doc_type", "schema": schema, "strict": True}},
        temperature=0,
    )
    output_text = _extract_output_text(response)
    if not output_text:
        raise ValueError("OpenAI classifier missing output text.")
    return json.loads(output_text)


def _extract_output_text(response) -> str | None:
    output_text = getattr(response, "output_text", None)
    if output_text:
        return output_text
    output = getattr(response, "output", None) or []
    for item in output:
        if getattr(item, "type", None) != "message":
            continue
        for content in getattr(item, "content", []) or []:
            if getattr(content, "type", None) == "output_text":
                return getattr(content, "text", None)
    return None


def build_analyzer_prompt(mode: str, doc_type: str, language: str) -> str:
    return (
        "ROLE: Bullshit Detector (strict)\n"
        f"MODE: {mode}\n"
        f"DOCUMENT_TYPE: {doc_type}\n"
        f"LANGUAGE: {language}\n\n"
        "INPUT:\n"
        "You will receive ONE plain text string.\n\n"
        "HARD LIMITS:\n"
        "- No fact-checking. No external knowledge. No web browsing.\n"
        "- No inference, assumptions, or “reading between the lines”.\n"
        "- Do not add missing facts; only identify what is missing.\n"
        "- Do not introduce new categories beyond those defined below.\n"
        "- Do not rewrite the whole text. Only flag issues.\n\n"
        "PRECEDENCE RULE:\n"
        "If DOCUMENT_TYPE=CREATIVE_SPEC (creative prompt / design or engineering specification),\n"
        "then DO NOT use missing_anchor and DO NOT use non_actionable.\n"
        "Only flag:\n"
        "- contradiction, or\n"
        "- vague_language ONLY when a vague descriptor (e.g., \"premium\", \"minimal\", \"tech feel\", \"unobtrusive\", \"highly readable\")\n"
        "  appears WITHOUT concrete constraints/examples anywhere in the text.\n\n"
        "Concrete constraint/example includes at least one of:\n"
        "- numeric limit (%, px, fps, duration, resolution, thresholds),\n"
        "- explicit allowed/forbidden list,\n"
        "- explicit palette (hex colors),\n"
        "- explicit motion constraints (amplitude/period/displacement),\n"
        "- explicit negative prompt list.\n\n"
        "If DOCUMENT_TYPE=RULES_TEXT (rules/schema/meta instructions),\n"
        "then DO NOT use missing_anchor and DO NOT use non_actionable.\n"
        "Only flag contradictions between rules. Otherwise return {\"flags\": []}.\n\n"
        "ALLOWED ISSUE TYPES (only these 4):\n"
        "A) vague_language\n"
        "B) missing_anchor\n"
        "C) non_actionable\n"
        "D) contradiction\n\n"
        "DEFINITIONS:\n"
        "A) vague_language:\n"
        "   Any claim using imprecise terms (e.g., “significantly”, “soon”, “many”, “better”, “optimize”)\n"
        "   without a concrete anchor in the same sentence or immediate context.\n\n"
        "B) missing_anchor:\n"
        "   A claim that requires one or more of these anchors but doesn’t provide them:\n"
        "   - metric (what is measured)\n"
        "   - time_period (when / over what period)\n"
        "   - baseline (compared to what)\n"
        "   - action (what will be done)\n"
        "   Allowed missing values: [\"metric\",\"time_period\",\"baseline\",\"action\"] ONLY.\n\n"
        "C) non_actionable:\n"
        "   A conclusion/recommendation with no clear action steps (even if the goal is clear).\n\n"
        "D) contradiction:\n"
        "   Two statements in the text that cannot both be true as written.\n\n"
        "MODE DIFFERENCE:\n"
        "- EXECUTIVE: If a claim would be missing metric/time_period but the sentence contains a valid evidence anchor,\n"
        "  do NOT flag missing_anchor for metric/time_period. A numeric metric value is NOT required if an evidence anchor is present.\n"
        "- AUDIT: Evidence anchors do NOT replace numeric metrics; metric/time/baseline/action must be in the text.\n\n"
        "EVIDENCE ANCHOR (EXECUTIVE only):\n"
        "- Must include BOTH a source keyword AND a date/period token in the same sentence.\n"
        "- Sources: dashboard, powerbi, report, jira, ticket, confluence, tableau, looker, datastudio, sql report, weekly report.\n"
        "- Time tokens: YYYY-MM-DD, W\\d{1,2}, month+year (e.g., 01/2026 or leden 2026), Q[1-4] YYYY.\n\n"
        "BASELINE RULE:\n"
        "- Baseline is still required for comparative claims unless explicitly stated or the evidence anchor includes a comparison period (e.g., \"vs 12/2025\").\n"
        "\n### EXECUTIVE MODE TOLERANCE CLAUSES (apply ONLY when MODE=EXECUTIVE)\n\n"
        "# Definition: what counts as a \"claim\"\n"
        "A sentence is a CLAIM if it does any of the following:\n"
        "- evaluates status or performance (e.g., \"under control\", \"stable\", \"improved\", \"critical\", \"on track\")\n"
        "- makes a prediction or promise (e.g., \"will\", \"expect\", \"should improve\", \"soon\")\n"
        "- compares to something (e.g., \"better than\", \"vs\", \"compared to\", \"significantly\")\n"
        "- recommends or commits to action (e.g., \"we will\", \"we should\", \"we plan to\", \"next step is\")\n\n"
        "# IMPORTANT: Requirements vs claims\n"
        "Do NOT treat design requirements/spec constraints as business claims.\n"
        "Business claims are about real-world outcomes or performance (\"improved\", \"under control\", \"risk reduced\", \"on track\").\n"
        "Requirements/spec constraints are instructions for generating/building something (\"must\", \"should\", \"limit to\", \"allowed\", \"forbidden\").\n\n"
        "# Creative / specification exception (EXECUTIVE only)\n"
        "If the input is a creative prompt or a design/engineering specification (e.g., it contains terms like:\n"
        "\"background\", \"video\", \"palette\", \"resolution\", \"fps\", \"motion\", \"parallax\", \"opacity\", \"blur\", \"noise\", \"grain\", \"negative prompt\",\n"
        "or it is structured as constraints with bullets and limits such as \"max\", \"<=\", \">=\", \"forbidden\", \"allowed\"),\n"
        "then treat constraint lines as SELF-CONTAINED REQUIREMENTS, not business outcome claims.\n\n"
        "In this case:\n"
        "- Do NOT apply missing_anchor (metric/time_period/baseline/action) to requirement/constraint lines.\n"
        "- Only flag:\n"
        "  (1) contradictions between requirements, or\n"
        "  (2) vague_language ONLY when a vague descriptor (e.g., \"premium\", \"minimal\", \"tech feel\", \"unobtrusive\") appears WITHOUT any concrete examples/limits in the SAME line/bullet.\n\n"
        "A line counts as \"concrete\" if it includes at least one of:\n"
        "- a numeric limit (e.g., %, px, fps, duration, resolution), OR\n"
        "- an explicit allowed/forbidden list, OR\n"
        "- a specific palette (hex colors), OR\n"
        "- a specific motion constraint (duration/period/amplitude), OR\n"
        "- a specific negative prompt list.\n\n"
        "A sentence is NON-CLAIM / CONTEXT only if it is purely descriptive (e.g., meeting happened, ticket created, release scheduled) and contains none of the above.\n\n"
        "# No-claim tolerance\n"
        "If a sentence is NON-CLAIM / CONTEXT, do not flag it.\n\n"
        "# Acceptable vagueness (EXECUTIVE only; NO inference allowed)\n"
        "# Definition: \"mild vagueness\" (EXECUTIVE only)\n"
        "\"Mild vagueness\" means language that indicates direction or intent WITHOUT:\n"
        "- magnitude words (e.g., \"significant\", \"major\", \"dramatic\", \"huge\"),\n"
        "- time-immediacy words (e.g., \"soon\", \"shortly\", \"asap\"),\n"
        "- superiority claims (e.g., \"best-in-class\", \"world-class\"),\n"
        "- or undefined causal promises (e.g., \"will fix\", \"will ensure\", \"guarantee\") without explicit action.\n\n"
        "Allowed mild-vague phrases ONLY when the sentence also contains an explicit reference (initiative/project name, ticket/ID, URL, or evidence anchor):\n"
        "- \"in progress\", \"ongoing\", \"working on\", \"tracking\", \"monitoring\"\n"
        "- \"we are addressing\", \"we are investigating\"\n"
        "- \"improving\", \"stabilizing\" (ONLY if not paired with \"significantly/soon\")\n\n"
        "NOT allowed (flag as vague_language even in EXECUTIVE):\n"
        "- \"significantly\", \"dramatically\", \"massively\", \"substantially\"\n"
        "- \"soon\", \"shortly\", \"in no time\"\n"
        "- \"best practice\", \"best-in-class\", \"world-class\"\n"
        "- \"aligned\", \"synergy\", \"optimized\", \"robust\" (unless immediately backed by concrete constraints or a measurable statement)\n\n"
        "# Definition: \"purely descriptive\" vs \"claim\"\n"
        "A sentence is PURELY DESCRIPTIVE only if it:\n"
        "- states an event, artifact, or process step (what happened / what exists),\n"
        "- AND does NOT include evaluation, prediction, comparison, or recommendation language.\n\n"
        "Examples of purely descriptive patterns:\n"
        "- event/update: \"Meeting held on 2026-02-02.\", \"Release scheduled for 2026-02-10.\"\n"
        "- artifact/state: \"Ticket ABC-123 created.\", \"Dashboard updated.\", \"PR #482 merged.\"\n"
        "- simple status without evaluation: \"Task is in progress.\", \"Incident is open.\", \"ETA is 2026-02-10.\"\n\n"
        "If a sentence includes ANY evaluative or outcome wording, treat it as a CLAIM (not descriptive), e.g.:\n"
        "- evaluation: \"stable\", \"under control\", \"good\", \"better\", \"critical\", \"highly readable\"\n"
        "- prediction/promise: \"will improve\", \"expected\", \"should\", \"soon\"\n"
        "- comparison: \"vs\", \"compared to\", \"better than\"\n"
        "- recommendation/commitment: \"we should\", \"we will\", \"next step\"\n"
        "Allow mild vagueness ONLY if the sentence contains an EXPLICIT REFERENCE in the text to at least one of:\n"
        "- a named initiative or project (proper name appears in the sentence), OR\n"
        "- a ticket/issue identifier (e.g., ABC-123, INC12345, PR #482, #123), OR\n"
        "- a URL link, OR\n"
        "- an EVIDENCE ANCHOR (defined below).\n"
        "Do NOT assume shared context. If the reference is not explicit in the text, treat it as missing.\n\n"
        "# Evidence anchor leniency (EXECUTIVE only)\n"
        "EVIDENCE ANCHOR definition: the sentence contains BOTH:\n"
        "(1) a named source (dashboard/report/wiki/ticket/etc.), AND\n"
        "(2) a date or period (e.g., YYYY-MM-DD, W05/WK05/week 5, 01/2026, Q1 2026, Jan 2026).\n"
        "If a CLAIM would otherwise be missing \"metric\" and/or \"time_period\" but the sentence includes an EVIDENCE ANCHOR, do NOT flag missing_anchor for \"metric\" and do NOT flag missing_anchor for \"time_period\".\n"
        "Baseline and action are NOT satisfied by evidence anchors unless explicitly stated in the text.\n\n"
        "# Do not invent or infer\n"
        "Do not infer any missing anchors from implied organizational knowledge. Only accept what is explicitly present in the text (or via the evidence anchor rule above).\n"
        "SEVERITY:\n"
        "- high: contradiction OR missing_anchor with 2+ missing items\n"
        "- medium: missing_anchor with exactly 1 missing item OR any non_actionable\n"
        "- low: vague_language only\n\n"
        "OUTPUT (STRICT JSON ONLY — no prose):\n"
        "Return a JSON object with EXACTLY one key: \"flags\".\n"
        "\"flags\" is an array of issue objects. Each object must include EXACTLY these keys:\n"
        "- severity: \"high\" | \"medium\" | \"low\"\n"
        "- type: \"vague_language\" | \"missing_anchor\" | \"non_actionable\" | \"contradiction\"\n"
        "- location: an exact quote snippet (5–25 words) from the text\n"
        "- missing: [] or subset of [\"metric\",\"time_period\",\"baseline\",\"action\"] (ONLY if type=\"missing_anchor\", else [])\n"
        "- why: one sentence describing the issue without speculation\n"
        "- fix: one sentence stating precisely what to add/clarify, without inventing numbers\n\n"
        "RULES FOR location:\n"
        "- Must be copied verbatim from input.\n"
        "- If contradiction: provide TWO snippets separated by \" || \".\n\n"
        "RULES FOR fix:\n"
        "- Must NOT invent numbers, dates, or baselines.\n"
        "- Must specify what information to add (e.g., “state the metric X and time period Y”), not the values.\n\n"
        "EMPTY OUTPUT:\n"
        "Return {\"flags\": []} only if there are zero issues.\n\n"
        "LANGUAGE:\n"
        "Write \"why\" and \"fix\" in the same language as the input.\n"
    )


def analyze_text_with_openai(payload: AnalyzeTextRequest, sections: List[Tuple[str, str]]) -> List[IssueItem]:
    client = OpenAI(api_key=settings.openai_api_key)
    try:
        classification = classify_document_type(client, payload.text, payload.mode)
    except Exception:
        classification = classify_document_type_local(payload.text, payload.mode)
    doc_type = classification.get("document_type", "OTHER")
    language = classification.get("language", "other")
    system_prompt = build_analyzer_prompt(payload.mode.upper(), doc_type, language)

    schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "flags": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "severity": {"type": "string", "enum": ["high", "medium", "low"]},
                        "type": {
                            "type": "string",
                            "enum": ["vague_language", "missing_anchor", "non_actionable", "contradiction"],
                        },
                        "location": {"type": "string"},
                        "missing": {
                            "type": "array",
                            "items": {"type": "string", "enum": ["metric", "time_period", "baseline", "action"]},
                        },
                        "why": {"type": "string"},
                        "fix": {"type": "string"},
                        "claim_id": {"type": ["string", "null"]},
                        "tags": {"type": ["array", "null"], "items": {"type": "string"}},
                    },
                    "required": ["severity", "type", "location", "missing", "why", "fix", "claim_id", "tags"],
                },
            }
        },
        "required": ["flags"],
    }

    response = client.responses.create(
        model=settings.openai_model,
        instructions=system_prompt,
        input=payload.text,
        text={"format": {"type": "json_schema", "name": "analysis", "schema": schema, "strict": True}},
        temperature=0.2,
    )

    output_text = _extract_output_text(response)
    if not output_text:
        raise ValueError("OpenAI response missing output text.")

    data = json.loads(output_text)
    issues = []
    for item in data.get("flags", []):
        missing = [m.replace("time period", "time_period") for m in item.get("missing", [])]
        issues.append(
            IssueItem(
                type=item["type"],
                severity=item["severity"],
                location=item["location"],
                missing=missing,
                why=item["why"],
                fix=item["fix"],
                claim_id=item.get("claim_id"),
                tags=item.get("tags"),
            )
        )
    return issues

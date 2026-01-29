# bullhshitcheck.com (Text-only MVP)

AI reviewer for written communication. It does not fact-check or analyze data. It evaluates how defensible your statements are and returns a structured roast.

## Structure

- `backend/app`: FastAPI app (analysis endpoint + legacy scaffolding)
- `frontend/app`: Next.js App Router UI (single-page analyzer)

## Quick start (local)

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

OpenAI (local):

Create `backend/.env.local` and paste your key:

```
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-5.2
```

Docker:

```bash
docker-compose up --build
```

## API (MVP)

`POST /analyze-text`

Request:

```json
{
  "text": "string",
  "tone": "polite | direct | brutal",
  "input_style": "plain | structured",
  "mode": "executive | audit"
}
```

Response:

```json
{
  "mode": "audit",
  "score": 68,
  "label": "RISKY",
  "counts": { "high": 3, "medium": 4, "low": 2 },
  "raw_points": 156,
  "score_base": 74,
  "hard_rules": { "low_only_cap": false, "high_floor": true, "contradiction_floor": false },
  "top_issues": [
    { "type": "missing_anchor", "severity": "high", "location": "Sales increased significantly.", "impact": 19 }
  ],
  "summary": {
    "high": 3,
    "medium": 4,
    "low": 2
  },
  "issues": [
    {
      "type": "missing_anchor",
      "severity": "high",
      "location": "Sales increased significantly.",
      "missing": ["metric", "time_period", "baseline"],
      "why": "Missing metric, time period, and baseline.",
      "fix": "Add the metric, time period, and baseline."
    }
  ]
}
```

## Evidence anchors (EXECUTIVE mode)

In EXECUTIVE mode, a valid evidence anchor can satisfy metric/time_period requirements.
It must include both a source keyword (dashboard/report/jira/etc.) and a date or period
(e.g., `W05`, `2026-02-02`, `01/2026`, `Q1 2026`). In AUDIT mode, anchors do not
replace numeric metrics.

Evidence anchors are language-tolerant (EN/CZ + no diacritics) and configurable via
`evidence_keywords` (UI) or env JSON lists (`EVIDENCE_SOURCE_KEYWORDS`, `EVIDENCE_TIME_PATTERNS`,
`EVIDENCE_SOURCE_ID_PATTERNS`).

## Sample request/response

Request:

```bash
curl -X POST http://localhost:8000/analyze-text \
  -H "Content-Type: application/json" \
  -d '{"text":"Sales increased significantly. We will continue to monitor the situation.","tone":"brutal","input_style":"plain"}'
```

Response:

```json
{
  "bullshit_score": 77,
  "summary": {
    "high": 1,
    "medium": 1,
    "low": 0
  },
  "flags": [
    {
      "severity": "high",
      "location": "Paragraph 1",
      "original_text": "Sales increased significantly.",
      "reason": "This won't hold up: Vague claim without the missing context: metric, time period, baseline.",
      "missing": ["metric", "time period", "baseline"],
      "rewrite": "Add the missing context (metric, time period, baseline)."
    },
    {
      "severity": "medium",
      "location": "Paragraph 1",
      "original_text": "We will continue to monitor the situation.",
      "reason": "This won't hold up: Non-actionable conclusion with no concrete next step.",
      "missing": ["action"],
      "rewrite": "Replace with a specific action, owner, and deadline."
    }
  ]
}
```

## Notes

- Text length is capped (~8k words) and very short input is rejected.
- No file uploads, no storage, no history.

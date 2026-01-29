from app.services.openai_analyze import classify_document_type_local, build_analyzer_prompt


def test_classify_creative_spec():
    text = "Background video, 4k, palette with #FFFFFF, fps 30."
    result = classify_document_type_local(text, "executive")
    assert result["document_type"] == "CREATIVE_SPEC"


def test_classify_rules_text():
    text = "ROLE: Bullshit Detector\nHARD LIMITS\nOUTPUT JSON schema"
    result = classify_document_type_local(text, "audit")
    assert result["document_type"] == "RULES_TEXT"


def test_classify_business_status():
    text = "We are on track and progress is stable."
    result = classify_document_type_local(text, "audit")
    assert result["document_type"] == "BUSINESS_STATUS"


def test_prompt_has_rules_precedence():
    prompt = build_analyzer_prompt("AUDIT", "RULES_TEXT", "en")
    assert "If DOCUMENT_TYPE=RULES_TEXT" in prompt

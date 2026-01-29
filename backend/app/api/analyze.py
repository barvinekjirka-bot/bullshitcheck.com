import logging

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from openai import OpenAIError

from app.models.schemas import AnalyzeTextRequest, AnalyzeTextResponse
from app.services.analyze import analyze_text, TextTooLongError
from app.services.extract_excel import extract_text_from_excel, extract_excel_metadata, extract_preview_from_excel

router = APIRouter(tags=["analysis"])
logger = logging.getLogger("app.analyze")


@router.post("/analyze-text", response_model=AnalyzeTextResponse)
def analyze_text_endpoint(payload: AnalyzeTextRequest):
    try:
        return analyze_text(payload)
    except TextTooLongError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except OpenAIError as exc:
        logger.exception("OpenAI request failed")
        raise HTTPException(status_code=502, detail="OpenAI request failed.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/analyze-file", response_model=AnalyzeTextResponse)
def analyze_file_endpoint(
    file: UploadFile = File(...),
    sheet: str = Form(...),
    columns: str = Form(...),
):
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Only .xlsx files are supported.")
    try:
        content = file.file.read()
        text = extract_text_from_excel(content, sheet, columns)
        payload = AnalyzeTextRequest(
            text=text,
            tone="brutal",
            input_style="structured",
            mode="audit",
        )
        return analyze_text(payload)
    except TextTooLongError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except OpenAIError as exc:
        logger.exception("OpenAI request failed")
        raise HTTPException(status_code=502, detail="OpenAI request failed.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/excel-metadata")
def excel_metadata_endpoint(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Only .xlsx files are supported.")
    try:
        content = file.file.read()
        return extract_excel_metadata(content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/excel-extract")
def excel_extract_endpoint(
    file: UploadFile = File(...),
    sheet: str = Form(...),
    columns: str = Form(...),
    row_template: str = Form(""),
):
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Only .xlsx files are supported.")
    try:
        content = file.file.read()
        text = extract_text_from_excel(content, sheet, columns)
        return {"text": text}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/excel-preview")
def excel_preview_endpoint(
    file: UploadFile = File(...),
    sheet: str = Form(...),
    columns: str = Form(...),
    row_template: str = Form(""),
):
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Only .xlsx files are supported.")
    try:
        content = file.file.read()
        return extract_preview_from_excel(content, sheet, columns, row_template.strip())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

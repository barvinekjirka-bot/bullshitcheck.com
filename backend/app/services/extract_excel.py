from io import BytesIO
from typing import List, Dict, Optional

import pandas as pd


def _parse_columns(columns: str) -> List[str]:
    parsed = [col.strip() for col in columns.split(",") if col.strip()]
    if not parsed:
        raise ValueError("At least one column is required.")
    return parsed


def extract_text_from_excel(content: bytes, sheet: str, columns: str) -> str:
    requested_columns = _parse_columns(columns)
    try:
        df = pd.read_excel(BytesIO(content), sheet_name=sheet)
    except ValueError as exc:
        raise ValueError(f"Sheet '{sheet}' not found.") from exc

    missing = [col for col in requested_columns if col not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {', '.join(missing)}")

    rows = []
    for _, row in df[requested_columns].iterrows():
        parts = []
        for col in requested_columns:
            value = row.get(col)
            if pd.isna(value):
                continue
            parts.append(f"{col}: {value}")
        if parts:
            rows.append(" | ".join(parts))

    text = "\n".join(rows).strip()
    if not text:
        raise ValueError("No readable text found in the selected columns.")
    return text


def extract_preview_from_excel(
    content: bytes, sheet: str, columns: str, row_template: Optional[str], limit: int = 5
) -> Dict[str, List[str]]:
    requested_columns = _parse_columns(columns)
    try:
        df = pd.read_excel(BytesIO(content), sheet_name=sheet)
    except ValueError as exc:
        raise ValueError(f"Sheet '{sheet}' not found.") from exc

    missing = [col for col in requested_columns if col not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {', '.join(missing)}")

    preview_rows: List[str] = []
    for _, row in df[requested_columns].head(limit).iterrows():
        context = {col: "" if pd.isna(row.get(col)) else str(row.get(col)) for col in requested_columns}
        if row_template:
            try:
                rendered = row_template.format(**context).strip()
            except KeyError as exc:
                raise ValueError(f"Template references unknown column: {exc}") from exc
        else:
            rendered = " | ".join([f"{col}: {context[col]}" for col in requested_columns if context[col] != ""])
        if rendered:
            preview_rows.append(rendered)

    return {"preview": preview_rows}


def extract_excel_metadata(content: bytes) -> Dict[str, List[str]]:
    try:
        sheets = pd.read_excel(BytesIO(content), sheet_name=None)
    except ValueError as exc:
        raise ValueError("Unable to read Excel file.") from exc

    metadata: Dict[str, List[str]] = {}
    for sheet_name, df in sheets.items():
        metadata[sheet_name] = [str(col) for col in df.columns]
    if not metadata:
        raise ValueError("No sheets found in the Excel file.")
    return {"sheets": list(metadata.keys()), "columns": metadata}

from io import BytesIO
from typing import Dict, Any
import pandas as pd


def parse_file(filename: str, content: bytes) -> Dict[str, Any]:
    lower = filename.lower()
    if lower.endswith(".csv"):
        df = pd.read_csv(BytesIO(content))
    elif lower.endswith(".xlsx"):
        df = pd.read_excel(BytesIO(content))
    else:
        raise ValueError("Unsupported file type")
    return {
        "name": filename,
        "rows": len(df.index),
        "columns": [str(c) for c in df.columns],
        "data": df,
    }

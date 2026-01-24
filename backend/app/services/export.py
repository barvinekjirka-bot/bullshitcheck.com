from typing import Dict, Any
from io import BytesIO
import pandas as pd


def export_xlsx(result: Dict[str, Any]) -> BytesIO:
    output = BytesIO()
    summary = pd.DataFrame([result.get("kpis", {})])
    actions = pd.DataFrame(result.get("actions", []))
    constraints = pd.DataFrame(result.get("constraints", []))

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        summary.to_excel(writer, index=False, sheet_name="Summary")
        actions.to_excel(writer, index=False, sheet_name="Action List")
        constraints.to_excel(writer, index=False, sheet_name="Data Quality")
    output.seek(0)
    return output

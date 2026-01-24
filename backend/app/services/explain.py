from typing import Dict


def explain_constraint(constraint: Dict) -> str:
    ctype = constraint.get("type", "constraint")
    if ctype == "capacity":
        return (
            "Line capacity is overloaded. Reduce the planned quantity, "
            "shift to another week, or add overtime."
        )
    return "Constraint detected. Review the inputs and adjust plan."

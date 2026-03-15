from __future__ import annotations

import json


def to_json(data) -> str:
    """Serialize object to pretty JSON string."""
    try:
        if hasattr(data, "model_dump"):
            data = data.model_dump()
        elif hasattr(data, "dict"):
            data = data.dict()
    except Exception:
        pass
    return json.dumps(data, ensure_ascii=False, indent=2)


def to_table(data) -> str:
    """Very small table-like formatter for local CLI use.

    NOTE: This is intentionally minimal; improve as needed for nicer output.
    """
    if hasattr(data, "model_dump"):
        data = data.model_dump()
    elif hasattr(data, "dict"):
        data = data.dict()

    if isinstance(data, dict) and "products" in data and isinstance(data["products"], list):
        rows = data["products"]
        headers = ["name", "bank", "rate", "type", "term"]
        lines = [" | ".join(headers)]
        lines.append("-" * len(lines[0]))
        for item in rows:
            lines.append(
                " | ".join(
                    str(item.get(key, ""))
                    for key in [
                        "product_name",
                        "bank_name",
                        "rate",
                        "product_type",
                        "term_months",
                    ]
                )
            )
        return "\n".join(lines)

    if isinstance(data, dict) and "statistics" in data and isinstance(data["statistics"], list):
        rows = data["statistics"]
        if not rows:
            return "(no data)"
        headers = ["date", "metric", "value", "unit", "category", "region"]
        lines = [" | ".join(headers), "-" * len(" | ".join(headers))]
        for row in rows:
            lines.append(" | ".join(str(row.get(h, "")) for h in headers))
        return "\n".join(lines)

    return to_json(data)

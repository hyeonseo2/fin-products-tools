from __future__ import annotations

from fss_tools.utils import to_json, to_table


def test_to_json_roundtrip():
    payload = {"hello": "world"}
    s = to_json(payload)
    assert '"hello": "world"' in s


def test_to_table_products():
    payload = {
        "products": [
            {
                "product_name": "P1",
                "bank_name": "B1",
                "rate": 3.0,
                "product_type": "saving",
                "term_months": 6,
            }
        ]
    }
    t = to_table(payload)
    assert "P1" in t and "B1" in t and "3.0" in t

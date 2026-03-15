from __future__ import annotations

import pytest

from fss_tools.config import Settings
from fss_tools.clients import FSSApiClient
from fss_tools.services import FSSDataService


class FakeClient(FSSApiClient):
    """Test double that avoids real network calls."""

    def __init__(self) -> None:
        # bypass real client init by not calling super().__init__
        self.settings = Settings(fss_api_key="x", fss_base_url="https://fake.local")

    def _resolve_endpoint(self, key: str, category: str | None = None) -> str:  # type: ignore[override]
        return {
            "finlife_products": "/finlifeapi/companySearch.json",
            "financial_statistics": "/kr/openApi/api/fnncMrkt.jsp",
            "financial_guides": "/kr/openApi/api/fcnInfo.jsp",
            "lifeplan": "/openapi/api/psCorpList.json",
            "fisis_statistics": "/openapi/statisticsInfoSearch.json",
        }.get(key, f"/{key}")

    def search_products(
        self,
        kind: str,
        query: str | None = None,
        page_no: int = 1,
        size: int = 20,
        top_fin_group_no: str = "020000",
        finance_cd: str | None = None,
        extra: dict | None = None,
    ):
        # Keep all product kinds mapped to same fixture response.
        # overview returns financial company-like rows for company search
        if kind == "overview":
            return {
                "result": {
                    "baseList": [
                        {"kor_co_nm": "국민은행", "fin_co_no": "001", "dcls_chrg_man": "서울", "ctg": "서울특별시"},
                        {"kor_co_nm": "신한은행", "fin_co_no": "002", "dcls_chrg_man": "부산", "ctg": "부산광역시"},
                    ],
                    "total_count": 2,
                    "now_page_no": page_no,
                }
            }

        return {
            "result": {
                "products": [
                    {
                        "productName": "A" if kind == "saving" else "B",
                        "kor_co_nm": "NH농협" if kind == "saving" else "IBK",
                        "intr_rate": "2.1" if kind == "saving" else 3.2,
                        "fin_co_no": "S1" if kind == "saving" else "D1",
                    }
                ],
                "total_count": 1,
                "now_page_no": page_no,
            }
        }

    # Backward-compatible methods used by callers.
    def search_savings(self, query: str | None = None, page_no: int = 1, size: int = 20, top_fin_group_no: str = "020000", finance_cd: str | None = None, extra: dict | None = None):
        return self.search_products("saving", query=query, page_no=page_no, size=size, top_fin_group_no=top_fin_group_no, finance_cd=finance_cd, extra=extra)

    def search_deposits(self, query: str | None = None, page_no: int = 1, size: int = 20, top_fin_group_no: str = "020000", finance_cd: str | None = None, extra: dict | None = None):
        return self.search_products("deposit", query=query, page_no=page_no, size=size, top_fin_group_no=top_fin_group_no, finance_cd=finance_cd, extra=extra)

    def get_statistics(self, category: str = "fnncMrkt", params: dict | None = None):
        return {
            "reponse": {
                "result": [{"date": "2026-03-01", "name": "new_accounts", "value1": 10}],
                "resultCnt": 1,
            }
        }

    def get_guides(self, kind: str = "fcnInfo", params: dict | None = None):
        return {
            "reponse": {
                "items": [{"id": "G1", "title": "가이드 1"}],
                "resultCnt": 1,
            }
        }

    def get_fisis_data(self, endpoint_key: str, params: dict | None = None):
        return {
            "result": {
                "list": [
                    {
                        "finance_cd": "0010927",
                        "finance_nm": "금융1",
                        "list_no": "SA001",
                        "list_nm": "자산총계",
                        "base_month": "202603",
                        "a": 100,
                        "unit": "억원",
                        "err_cd": "000",
                    }
                ],
                "total_count": 1,
            }
        }

    def get_lifeplan_data(self, endpoint_key: str, params: dict | None = None):
        return {
            "list": [
                {
                    "company": "연금저축사 A",
                    "earnRate": 3.4,
                    "area": "1",
                    "baseYear": "2026",
                    "baseYm": "202603",
                }
            ],
            "count": 1,
        }


@pytest.fixture
def service() -> FSSDataService:
    return FSSDataService(FakeClient())

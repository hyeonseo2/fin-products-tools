from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests
from requests import Response

from fss_tools.config import Settings


class FSSApiError(RuntimeError):
    """API request failed or returned unexpected response."""


@dataclass
class FSSApiClient:
    """Thin HTTP client for FSS Open APIs.

    Supports 3 families:
    1) `finlife` (은행/증권/보험 등 상품조회)
    2) `fss` (금융감독원 openApi/jsp 기반)
    3) `fisis` (통합통계 API + 금융통계정보)
    """

    settings: Settings

    BASE_URLS = {
        "finlife": "https://finlife.fss.or.kr",
        "fss": "https://www.fss.or.kr",
        "fisis": "https://fisis.fss.or.kr",
    }

    ENDPOINTS = {
        # 금융상품한눈에 (오픈 API 목록 기준으로 7개 서비스로 제한)
        "finlife_products": {
            "default": "/finlifeapi/companySearch.json",
            "overview": "/finlifeapi/companySearch.json",
            "saving": "/finlifeapi/savingProductsSearch.json",
            "deposit": "/finlifeapi/depositProductsSearch.json",
            "pension_saving": "/finlifeapi/annuitySavingProductsSearch.json",
            "mortgage": "/finlifeapi/mortgageLoanProductsSearch.json",
            "jeonse": "/finlifeapi/rentHouseLoanProductsSearch.json",
            "personal_loan": "/finlifeapi/creditLoanProductsSearch.json",
        },

        # 기존 금융통계·동향 목록
        "financial_statistics": {
            "default": "/fss/kr/openApi/api/fnncMrkt.jsp",
            "fnncMrkt": "/fss/kr/openApi/api/fnncMrkt.jsp",
            "bankMngmt": "/fss/kr/openApi/api/bankMngmt.jsp",
            "invtTrend": "/fss/kr/openApi/api/invtTrend.jsp",
        },

        # 소비자정보/금융감독제도/관련 가이드류
        "financial_guides": {
            "default": "/fss/kr/openApi/api/fcnInfo.jsp",
            "fcnInfo": "/fss/kr/openApi/api/fcnInfo.jsp",
            "tip": "/fss/kr/openApi/api/tip.jsp",
            "recruitInfo": "/fss/kr/openApi/api/recruitInfo.jsp",
            "bodoInfo": "/fss/kr/openApi/api/bodoInfo.jsp",
            "fnncMngInfo": "/fss/kr/openApi/api/fnncMngInfo.jsp",
            "fvsttGnrl": "/fss/kr/openApi/api/fvsttGnrl.jsp",
            "fealmMng": "/fss/kr/openApi/api/fealmMng.jsp",
        },

        # 통합연금포털
        "lifeplan": {
            "psCorpList": "/openapi/api/psCorpList.json",
            "psProdList": "/openapi/api/psProdList.json",
            "psGuaranteedProdList": "/openapi/api/psGuaranteedProdList.json",
            "rpCorpResultList": "/openapi/api/rpCorpResultList.json",
            "rpCorpBurdenRatioList": "/openapi/api/rpCorpBurdenRatioList.json",
            "rpCorpCustomFeeList": "/openapi/api/rpCorpCustomFeeList.json",
            "rpGuaranteedProdSupplyList": "/openapi/api/rpGuaranteedProdSupplyList.json",
            "rpGuaranteedProdList": "/openapi/api/rpGuaranteedProdList.json",
            "pensionStat": "/openapi/api/pensionStat.json",
            "publicPensionStat": "/openapi/api/publicPensionStat.json",
            "personalPensionStat": "/openapi/api/personalPensionStat.json",
            "retirementPensionStat": "/openapi/api/retirementPensionStat.json",
        },

        # 금융통계정보 (FISIS)
        "fisis_statistics": {
            "default": "/openapi/statisticsInfoSearch.json",
            "statisticsInfoSearch": "/openapi/statisticsInfoSearch.json",
            "statisticsListSearch": "/openapi/statisticsListSearch.json",
            "accountListSearch": "/openapi/accountListSearch.json",
            "companySearch": "/openapi/companySearch.json",
        },
    }

    def __post_init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json"})

    def _build_url(self, path: str, *, provider: str) -> str:
        if path.startswith("http://") or path.startswith("https://"):
            return path
        base = self.BASE_URLS.get(provider, self.BASE_URLS["fss"])
        return base.rstrip("/") + "/" + path.lstrip("/")

    @staticmethod
    def _parse_json(response: Response) -> dict[str, Any]:
        try:
            return response.json()
        except ValueError as exc:  # pragma: no cover - runtime JSON mismatch
            raise FSSApiError(f"Failed to parse JSON response: {exc}") from exc

    def _request(self, method: str, path: str, *, provider: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        url = self._build_url(path, provider=provider)
        query = dict(params or {})

        # 공통 인증키 규칙
        if provider == "finlife":
            query.setdefault("auth", self.settings.fss_api_key)
            query.setdefault("topFinGrpNo", "020000")
            query.setdefault("pageNo", 1)
            query.setdefault("apiType", "json")
            response = self.session.request(method="GET", url=url, params=query, timeout=30)
        elif provider == "fss":
            query.setdefault("authKey", self.settings.fss_api_key)
            query.setdefault("apiType", "json")
            response = self.session.request(method="POST", url=url, data=query, timeout=30)
        elif provider == "fisis":
            # FISIS uses auth + lang as required for openapi endpoints.
            query.setdefault("auth", self.settings.fss_api_key)
            query.setdefault("lang", "kr")
            # FISIS examples show .json/.xml/.xls response type; keep json for SDK.
            response = self.session.request(method="GET", url=url, params=query, timeout=30)
        else:
            response = self.session.request(method=method, url=url, params=query, timeout=30)

        if not response.ok:
            raise FSSApiError(f"API request failed ({response.status_code}): {response.text}")

        return self._parse_json(response)

    def _resolve_endpoint(self, key: str, category: str | None = None) -> str:
        endpoint = self.ENDPOINTS.get(key)
        if endpoint is None:
            raise FSSApiError(f"Unknown API key: {key}")

        if isinstance(endpoint, dict):
            endpoint_map = endpoint
            if category:
                resolved = endpoint_map.get(category)
                if resolved is None:
                    resolved = endpoint_map.get(category.replace("-", ""))
                endpoint = resolved
            else:
                endpoint = endpoint_map.get("default")
            if not isinstance(endpoint, str):
                raise FSSApiError(f"Unknown endpoint category '{category}' for '{key}'")
        return endpoint

    def search_products(
        self,
        kind: str,
        query: str | None = None,
        page_no: int = 1,
        size: int = 20,
        top_fin_group_no: str = "020000",
        finance_cd: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {
            "topFinGrpNo": top_fin_group_no,
            "pageNo": page_no,
            "numOfRows": size,
        }
        # finlife spec uses financeCd (회사코드 또는 명) for filtering.
        if finance_cd:
            params["financeCd"] = finance_cd
        elif query:
            params["financeCd"] = query
        if extra:
            params.update(extra)
        return self._request("GET", self._resolve_endpoint("finlife_products", kind), provider="finlife", params=params)

    def search_savings(
        self,
        query: str | None = None,
        page_no: int = 1,
        size: int = 20,
        top_fin_group_no: str = "020000",
        finance_cd: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self.search_products("saving", query, page_no, size, top_fin_group_no, finance_cd, extra)

    def search_deposits(
        self,
        query: str | None = None,
        page_no: int = 1,
        size: int = 20,
        top_fin_group_no: str = "020000",
        finance_cd: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self.search_products("deposit", query, page_no, size, top_fin_group_no, finance_cd, extra)

    def get_statistics(
        self,
        category: str = "fnncMrkt",
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            self._resolve_endpoint("financial_statistics", category),
            provider="fss",
            params=params or {},
        )

    def get_guides(
        self,
        kind: str = "fcnInfo",
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            self._resolve_endpoint("financial_guides", kind),
            provider="fss",
            params=params or {},
        )

    def get_lifeplan_data(
        self,
        endpoint_key: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "GET",
            self._resolve_endpoint("lifeplan", endpoint_key),
            provider="fss",
            params=params or {},
        )

    def get_fisis_data(
        self,
        endpoint_key: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "GET",
            self._resolve_endpoint("fisis_statistics", endpoint_key),
            provider="fisis",
            params=params or {},
        )

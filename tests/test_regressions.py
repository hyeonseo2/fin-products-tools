from __future__ import annotations

import pytest

from fss_tools.clients import FSSApiClient, FSSApiError
from fss_tools.config import Settings
from fss_tools.services import FSSDataService


def test_resolve_endpoint_handles_unknown_category_cleanly():
    client = FSSApiClient(Settings(fss_api_key="x"))
    with pytest.raises(FSSApiError):
        client._resolve_endpoint("finlife_products", "not-exists")


def test_pick_list_accepts_root_list_payload():
    payload = [{"a": 1}, {"b": 2}, "x", 1]
    rows = FSSDataService._pick_list(payload, ("list", "items"))
    assert rows == [{"a": 1}, {"b": 2}]

import pytest

from bnm_open_data_mcp import bnm

pytestmark = pytest.mark.anyio


async def test_small_dataset():
    result = await bnm.read_dataset("fx_turnover_daily")

    assert result["returned_rows"] == 100
    assert len(result["rows"]) == 100
    assert result["columns"] == ["date", "value"]
    assert result["rows"][-1][0] == result["latest_data_date"]
    assert result["latest_data_date"] >= "2026-11-27"
    assert result["total_rows"] >= 2913
    assert result["truncated"] is True
    assert result["dataset"] == {
        "slug": "fx_turnover_daily",
        "name": "Daily Foreign Exchange Market Turnover",
        "description": "Daily total turnover in the onshore ringgit foreign exchange market, in US dollars.",
        "url": "https://data.bnm.gov.my/data-catalogue/fx_turnover_daily",
    }
    assert result["source"] == "Source: Bank Negara Malaysia"
    assert result["terms_url"] == "https://data.bnm.gov.my/terms-of-use"

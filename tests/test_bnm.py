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


async def test_cap():
    result = await bnm.read_dataset("indicative_yields_contributor_daily", limit=5000)

    assert result["returned_rows"] == 1000
    assert len(result["rows"]) == 1000
    assert result["total_rows"] >= 2468993
    assert result["truncated"] is True
    assert result["note"] == (
        f"Asked for 5,000 rows; the cap is 1,000. Showing the newest 1,000 of {result['total_rows']:,} rows."
    )


async def test_period_note():
    result = await bnm.read_dataset("external_reserves_monthly")

    latest = result["latest_data_date"]
    assert latest >= "2026-10-01"
    assert latest.endswith("-01")
    day = bnm.datetime.date.fromisoformat(latest)
    assert result["note"].endswith(
        f"Each row is dated the first day of its period, so {latest} is the period that starts on "
        f"1 {day:%B} {day.year}."
    )


async def test_no_period_note_on_daily_data():
    result = await bnm.read_dataset("fx_turnover_daily")

    assert "first day of its period" not in result["note"]


async def test_undated():
    result = await bnm.read_dataset("bond_ratings")

    assert result["returned_rows"] == 24
    assert result["total_rows"] == 24
    assert result["truncated"] is False
    assert result["latest_data_date"] == "not dated"
    assert result["note"] == "Showing all 24 rows."

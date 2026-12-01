import httpx2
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


async def test_unknown_slug():
    with pytest.raises(bnm.DatasetNotFound, match=r"^No dataset named fx_turnover_weekly on data\.bnm\.gov\.my\.$"):
        await bnm.read_dataset("fx_turnover_weekly")


async def test_bad_slug_never_reaches_a_url(monkeypatch):
    monkeypatch.setattr(bnm, "client", None)

    with pytest.raises(bnm.DatasetNotFound, match=r"^No dataset named \.\./terms-of-use on data\.bnm\.gov\.my\.$"):
        await bnm.read_dataset("../terms-of-use")


async def test_site_down(monkeypatch):
    calls = []

    def time_out(request):
        calls.append(request.url.path)
        raise httpx2.ReadTimeout("no answer", request=request)

    monkeypatch.setattr(
        bnm, "client", lambda: httpx2.AsyncClient(base_url=bnm.BASE_URL, transport=httpx2.MockTransport(time_out))
    )

    with pytest.raises(bnm.SiteDown, match=r"^data\.bnm\.gov\.my did not answer\.$"):
        await bnm.read_dataset("fx_turnover_daily")
    assert sorted(calls) == ["/data-catalogue/fx_turnover_daily", "/dataset/fx_turnover_daily.parquet"]


async def test_slug_with_trailing_newline_is_rejected(monkeypatch):
    monkeypatch.setattr(bnm, "client", None)

    with pytest.raises(bnm.DatasetNotFound, match=r"^No dataset named fx_turnover_daily\n on data\.bnm\.gov\.my\.$"):
        await bnm.read_dataset("fx_turnover_daily\n")


async def test_series_over_period():
    result = await bnm.read_dataset(
        "kijang_emas_daily", start_date="2026-11", end_date="2026-11", filters={"weight": "one_oz"}
    )

    assert result["matched_rows"] == 20
    assert result["returned_rows"] == 20
    assert result["truncated"] is False
    assert result["total_rows"] >= 18783
    assert result["rows"][0][:2] == ["2026-11-02", "one_oz"]
    assert result["rows"][-1] == ["2026-11-30", "one_oz", 16116.0, 15489.0]
    assert {row[1] for row in result["rows"]} == {"one_oz"}
    assert result["range"] == {"start": "2026-11-01", "end": "2026-11-30"}
    assert result["filters"] == {"weight": "one_oz"}
    assert result["note"] == "20 rows match the filters. Showing all 20."


async def test_month_dates():
    result = await bnm.read_dataset(
        "external_reserves_monthly",
        start_date="2026-01",
        end_date="2026-10",
        filters={"item": "net_international_reserves"},
    )

    assert result["matched_rows"] == 10
    assert [row[0] for row in result["rows"]] == [f"2026-{month:02}-01" for month in range(1, 11)]
    assert {row[1] for row in result["rows"]} == {"net_international_reserves"}
    assert result["range"] == {"start": "2026-01-01", "end": "2026-10-31"}


@pytest.mark.parametrize(
    "text, side, day",
    [
        ("2024", "start", bnm.datetime.date(2024, 1, 1)),
        ("2024", "end", bnm.datetime.date(2024, 12, 31)),
        ("2026-02", "end", bnm.datetime.date(2026, 2, 28)),
        ("2024-02", "end", bnm.datetime.date(2024, 2, 29)),
        ("2026-11-15", "end", bnm.datetime.date(2026, 11, 15)),
    ],
)
def test_parse_period(text, side, day):
    assert bnm.parse_period(text, side) == day


@pytest.mark.parametrize("text", ["2026-13", "2026-02-30", "2026-1", "November 2026", "", "2026-00", "2026-11-00"])
@pytest.mark.parametrize("side", ["start", "end"])
def test_parse_period_rejects(text, side):
    with pytest.raises(bnm.BadInput, match=rf"^{side}_date must be YYYY, YYYY-MM or YYYY-MM-DD\.$"):
        bnm.parse_period(text, side)


async def test_range_over_cap():
    result = await bnm.read_dataset("indicative_yields_contributor_daily", limit=1000, start_date="2026")

    matched = result["matched_rows"]
    assert matched >= 77312
    assert result["returned_rows"] == 1000
    assert result["truncated"] is True
    assert result["rows"][-1][0] == result["latest_data_date"]
    assert result["rows"][0][0] >= "2026-01-01"
    assert result["note"] == f"{matched:,} rows match the filters. Showing the newest 1,000."
    assert "filters" not in result


async def test_filter_miss_lists_values():
    result = await bnm.read_dataset("kijang_emas_daily", filters={"weight": "1oz"})

    assert result["rows"] == []
    assert result["matched_rows"] == 0
    assert result["truncated"] is False
    assert result["note"] == "No row has weight 1oz. weight has these values: one_oz, half_oz, quarter_oz."


async def test_filter_miss_on_many_values():
    result = await bnm.read_dataset("kijang_emas_daily", filters={"selling": 1})

    assert result["rows"] == []
    count = int(result["note"].split(" selling has ")[1].split(" values")[0].replace(",", ""))
    assert count > 50
    assert result["note"] == f"No row has selling 1. selling has {count:,} values. Read without this filter to see some."


async def test_filter_on_number():
    result = await bnm.read_dataset(
        "kijang_emas_daily",
        start_date="2026-11",
        end_date="2026-11",
        filters={"selling": [16116, "16798"], "weight": "ONE_OZ"},
    )

    assert [row[:3] for row in result["rows"]] == [["2026-11-02", "one_oz", 16798.0], ["2026-11-30", "one_oz", 16116.0]]


async def test_empty_range():
    result = await bnm.read_dataset("kijang_emas_daily", start_date="2030", end_date="2030")

    assert result["rows"] == []
    assert result["note"] == (
        f"No rows from 2030-01-01 to 2030-12-31. The dataset runs from 2001-07-23 to {result['latest_data_date']}."
    )


@pytest.mark.parametrize(
    "slug, inputs, message",
    [
        ("bond_ratings", {"start_date": "2024"}, "bond_ratings has no date column, so it can't be filtered by date."),
        (
            "kijang_emas_daily",
            {"filters": {"metal": "gold"}},
            "kijang_emas_daily has no column named metal. Its columns are date, weight, selling, buying.",
        ),
        ("kijang_emas_daily", {"start_date": "2026-13"}, "start_date must be YYYY, YYYY-MM or YYYY-MM-DD."),
        (
            "kijang_emas_daily",
            {"start_date": "2026-10", "end_date": "2026-01"},
            "start_date 2026-10 is after end_date 2026-01.",
        ),
    ],
)
async def test_bad_filters(slug, inputs, message):
    with pytest.raises(bnm.BadInput) as error:
        await bnm.read_dataset(slug, **inputs)
    assert str(error.value) == message


async def test_empty_list_filter_matches_nothing():
    result = await bnm.read_dataset("kijang_emas_daily", filters={"weight": []})

    assert result["matched_rows"] == 0
    assert result["rows"] == []


async def test_number_too_big_for_the_column_matches_nothing():
    result = await bnm.read_dataset("kijang_emas_daily", filters={"selling": 2**70})

    assert result["matched_rows"] == 0
    assert result["note"].startswith(f"No row has selling {2**70}.")

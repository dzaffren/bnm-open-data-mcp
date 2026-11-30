import pytest

from bnm_open_data_mcp import catalogue

pytestmark = pytest.mark.anyio


@pytest.mark.parametrize(
    ("words", "count", "slug", "title"),
    [
        ("international reserves", 3, "international_reserves_biweekly", "Biweekly International Reserves"),
        ("ringgit exchange rate", 6, "exchangerates_daily_0900", "Daily Exchange Rates (0900)"),
    ],
)
async def test_find(words, count, slug, title):
    result = await catalogue.find(words)

    assert result["query"] == words
    assert result["total_matches"] >= count
    assert result["returned"] == len(result["datasets"]) == result["total_matches"]
    assert result["truncated"] is False
    assert result["note"] == f"{result['total_matches']} datasets match."
    first = result["datasets"][0]
    assert first["slug"] == slug
    assert first["title"] == title
    assert first["url"] == f"https://data.bnm.gov.my/data-catalogue/{slug}"
    for match in result["datasets"]:
        assert list(match) == ["slug", "title", "description", "frequency", "first_date", "latest_date", "url"]
        assert match["description"]
    assert result["source"] == "Source: Bank Negara Malaysia"
    assert result["terms_url"] == "https://data.bnm.gov.my/terms-of-use"


async def test_find_dates():
    result = await catalogue.find("international reserves")

    first = result["datasets"][0]
    assert first["frequency"] == "biweekly"
    assert first["first_date"] == "1998-01-15"
    assert first["latest_date"] >= "2026-11-13"


async def test_undated():
    result = await catalogue.find("bond_ratings")

    match = next(m for m in result["datasets"] if m["slug"] == "bond_ratings")
    assert match["first_date"] == "not dated"
    assert match["latest_date"] == "not dated"

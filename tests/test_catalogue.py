from pathlib import Path

import httpx2
import pytest

from bnm_open_data_mcp import bnm, catalogue, server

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


async def test_cap():
    result = await catalogue.find("islamic")

    total = result["total_matches"]
    assert total >= 35
    assert result["returned"] == len(result["datasets"]) == 10
    assert result["truncated"] is True
    assert result["note"] == f"Showing 10 of {total} matches. Ask for up to 50 with limit."


async def test_limit_over_cap():
    result = await catalogue.find("monthly", limit=80)

    total = result["total_matches"]
    assert total > 50
    assert result["returned"] == len(result["datasets"]) == 50
    assert result["note"] == f"Asked for 80 matches; the cap is 50. Showing 50 of {total} matches."


async def test_title_hits_first():
    result = await catalogue.find("islamic", limit=50)

    in_title = ["islamic" in m["title"].lower() for m in result["datasets"]]
    assert in_title == sorted(in_title, reverse=True)
    assert True in in_title and False in in_title


async def test_no_match_and_sections():
    result = await catalogue.find("")

    sections = result["sections"]
    count = len(sections)
    assert count >= 35
    assert sections[0]["section"] == "financial-markets-interest-rates"
    assert sections[1]["section"] == "financial-markets-foreign-exchange"
    assert sections[1]["datasets"] >= 16
    total = sum(s["datasets"] for s in sections)
    assert total >= 215
    assert result == {
        "query": "",
        "sections": sections,
        "note": f"{count} sections, {total} datasets. Search with a section's words to list its datasets.",
        "source": "Source: Bank Negara Malaysia",
        "terms_url": "https://data.bnm.gov.my/terms-of-use",
    }

    miss = await catalogue.find("forex")

    assert miss["total_matches"] == miss["returned"] == 0
    assert miss["datasets"] == []
    assert miss["note"] == f'No dataset matches "forex". Search with no words to list the {count} sections.'


async def test_only_spaces_lists_sections():
    result = await catalogue.find("   ")

    assert result["query"] == "   "
    assert len(result["sections"]) >= 35


def _mock(monkeypatch, handler):
    calls = []

    def record(request):
        calls.append(request.url.path)
        return handler(request)

    monkeypatch.setattr(
        bnm, "client", lambda: httpx2.AsyncClient(base_url=bnm.BASE_URL, transport=httpx2.MockTransport(record))
    )
    return calls


async def test_site_down(monkeypatch):
    def time_out(request):
        raise httpx2.ReadTimeout("no answer", request=request)

    calls = _mock(monkeypatch, time_out)

    with pytest.raises(bnm.SiteDown, match=r"^data\.bnm\.gov\.my did not answer\.$"):
        await catalogue.find("international reserves")
    assert calls == ["/data-catalogue"]


async def test_no_rows(monkeypatch):
    page = (Path(__file__).parent / "fixtures" / "catalogue_no_rows.html").read_text()
    calls = _mock(monkeypatch, lambda request: httpx2.Response(200, text=page))

    with pytest.raises(catalogue.CatalogueUnreadable, match=r"^Could not read the data\.bnm\.gov\.my catalogue\.$"):
        await catalogue.find("international reserves")
    assert calls == ["/data-catalogue"]

    result = await server.find_dataset("international reserves")

    assert result.is_error
    assert result.content[0].text == "Could not read the data.bnm.gov.my catalogue."


async def test_one_match_reads_as_singular():
    result = await catalogue.find("kijang emas daily")

    assert result["total_matches"] == 1
    assert result["note"] == "1 dataset matches."

from pathlib import Path

import httpx2
import pytest
from mcp import Client

from bnm_open_data_mcp import bnm, metadata, server

pytestmark = pytest.mark.anyio

FIXTURES = Path(__file__).parent / "fixtures"


async def test_explain():
    result = await metadata.explain("kijang_emas_daily")

    assert result["dataset"] == {
        "slug": "kijang_emas_daily",
        "name": "Daily Kijang Emas Prices",
        "description": result["dataset"]["description"],
        "url": "https://data.bnm.gov.my/data-catalogue/kijang_emas_daily",
    }
    assert "ringgit" in result["dataset"]["description"]
    fields = {field["name"]: field for field in result["fields"]}
    assert list(fields) == ["date", "weight", "selling", "buying"]
    for field in fields.values():
        assert set(field) >= {"name", "type", "title", "description"}
        assert field["title"] and field["description"]
    assert fields["selling"]["type"] == "Float"
    assert "values" not in fields["selling"]
    assert fields["weight"]["values"] == {"one_oz": "1 oz", "half_oz": "½ oz", "quarter_oz": "¼ oz"}
    assert "In ringgit per coin" in fields["selling"]["description"]
    assert result["methodology"]
    assert [d["term"] for d in result["definitions"]] == ["Selling price", "Buying price"]
    assert result["frequency"] == "daily"
    assert result["status"] == "active"
    assert result["first_observation"] == "23 Jul 2001"
    assert result["last_updated"] >= "2026-11-30"
    assert result["next_update"] > result["last_updated"]
    assert result["citation"] == {
        "author": "Bank Negara Malaysia",
        "title": "Daily Kijang Emas Prices",
        "year": "2026",
        "url": "https://data.bnm.gov.my/data-catalogue/kijang_emas_daily",
    }
    assert result["note"] is None
    assert result["source"] == "Source: Bank Negara Malaysia"
    assert result["terms_url"] == "https://data.bnm.gov.my/terms-of-use"


async def test_methodology_pending():
    result = await metadata.explain("auction_results")
    if result["methodology"] is not None:
        pytest.skip("BNM has published the methodology for auction_results.")

    assert len(result["fields"]) == 19
    assert result["note"] == "BNM has not published the methodology for this dataset yet."


async def test_discontinued():
    result = await metadata.explain("liquidity_framework_monthly")
    if result["status"] != "discontinued":
        pytest.skip("liquidity_framework_monthly is no longer discontinued.")

    assert result["last_observation"] == "May 2015"
    assert result["next_update"] is None
    assert result["note"].startswith("BNM no longer updates this dataset. Its last observation is May 2015.")


async def test_unknown_slug():
    with pytest.raises(bnm.DatasetNotFound, match=r"^No dataset named fx_turnover_weekly on data\.bnm\.gov\.my\.$"):
        await metadata.explain("fx_turnover_weekly")


def _serve(monkeypatch, handler):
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

    calls = _serve(monkeypatch, time_out)

    with pytest.raises(bnm.SiteDown, match=r"^data\.bnm\.gov\.my did not answer\.$"):
        await metadata.explain("kijang_emas_daily")
    assert calls == ["/data-catalogue/kijang_emas_daily"]


async def test_no_island(monkeypatch):
    page = (FIXTURES / "no_island.html").read_text()
    calls = _serve(monkeypatch, lambda request: httpx2.Response(200, text=page))

    with pytest.raises(metadata.MetadataUnreadable, match=r"^Could not read the metadata for kijang_emas_daily\.$"):
        await metadata.explain("kijang_emas_daily")
    assert calls == ["/data-catalogue/kijang_emas_daily"]
    assert issubclass(metadata.MetadataUnreadable, bnm.BnmError)


def test_decode_props():
    props = '{"data":[0,{"title":[0,"T"],"notes":[0,null],"fields":[1,[[0,{"name":[0,"date"]}]]]}],"id":[0,"x"]}'

    assert metadata.decode_props(props) == {
        "data": {"title": "T", "notes": None, "fields": [{"name": "date"}]},
        "id": "x",
    }


def test_decode_props_unknown_wrapper():
    with pytest.raises(ValueError):
        metadata.decode_props('{"data":[0,{"when":[3,"2026-11-30"]}]}')


async def test_other_tools_point_to_explain():
    async with Client(server.mcp) as client:
        tools = {tool.name: tool.description for tool in (await client.list_tools()).tools}

    assert tools["read_dataset"].endswith("Call explain_dataset to learn what each column means and its unit.")
    assert tools["find_dataset"].endswith("Call explain_dataset for a dataset's columns and method.")

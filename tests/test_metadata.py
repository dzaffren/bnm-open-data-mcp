import pytest

from bnm_open_data_mcp import bnm, metadata

pytestmark = pytest.mark.anyio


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


def test_decode_props():
    props = '{"data":[0,{"title":[0,"T"],"notes":[0,null],"fields":[1,[[0,{"name":[0,"date"]}]]]}],"id":[0,"x"]}'

    assert metadata.decode_props(props) == {
        "data": {"title": "T", "notes": None, "fields": [{"name": "date"}]},
        "id": "x",
    }


def test_decode_props_unknown_wrapper():
    with pytest.raises(ValueError):
        metadata.decode_props('{"data":[0,{"when":[3,"2026-11-30"]}]}')

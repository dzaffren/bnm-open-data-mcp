import subprocess
from pathlib import Path

import pytest
from mcp import Client
from mcp.client.stdio import StdioServerParameters

pytestmark = pytest.mark.anyio


@pytest.fixture(scope="module")
def wheel(tmp_path_factory):
    out = tmp_path_factory.mktemp("dist")
    subprocess.run(["uv", "build", "--wheel", "--out-dir", str(out)], check=True, capture_output=True)
    return next(out.glob("*.whl"))


@pytest.fixture
def server(wheel):
    return StdioServerParameters(command="uvx", args=["--from", str(wheel), "bnm-open-data-mcp"])


async def test_stdio_read(server):
    async with Client(server) as client:
        tools = await client.list_tools()
        tool = next(t for t in tools.tools if t.name == "read_dataset")
        assert tool.annotations.read_only_hint is True
        assert tool.annotations.open_world_hint is True

        result = await client.call_tool("read_dataset", {"slug": "fx_turnover_daily"})

    assert not result.is_error
    data = result.structured_content
    assert data["dataset"]["name"] == "Daily Foreign Exchange Market Turnover"
    assert data["dataset"]["url"] == "https://data.bnm.gov.my/data-catalogue/fx_turnover_daily"
    assert data["latest_data_date"] >= "2026"
    assert data["source"] == "Source: Bank Negara Malaysia"
    assert '"source": "Source: Bank Negara Malaysia"' in result.content[0].text


async def test_stdio_filtered_read(server):
    async with Client(server) as client:
        result = await client.call_tool(
            "read_dataset",
            {"slug": "kijang_emas_daily", "start_date": "2026-11", "end_date": "2026-11", "filters": {"weight": "one_oz"}},
        )

    assert not result.is_error
    data = result.structured_content
    assert data["matched_rows"] == 20
    assert len(data["rows"]) == 20
    assert data["rows"][0][:2] == ["2026-11-02", "one_oz"]
    assert data["rows"][-1] == ["2026-11-30", "one_oz", 16116.0, 15489.0]
    assert data["source"] == "Source: Bank Negara Malaysia"


async def test_stdio_errors(server):
    async with Client(server) as client:
        unknown = await client.call_tool("read_dataset", {"slug": "fx_turnover_weekly"})
        zero = await client.call_tool("read_dataset", {"slug": "fx_turnover_daily", "limit": 0})

    assert unknown.is_error
    assert unknown.content[0].text == "No dataset named fx_turnover_weekly on data.bnm.gov.my."
    assert zero.is_error


async def test_stdio_find_then_read(server):
    async with Client(server) as client:
        tools = await client.list_tools()
        tool = next(t for t in tools.tools if t.name == "find_dataset")
        assert tool.annotations.read_only_hint is True
        assert tool.annotations.open_world_hint is True

        found = await client.call_tool("find_dataset", {"query": "international reserves"})
        assert not found.is_error
        first = found.structured_content["datasets"][0]
        assert first["slug"] == "international_reserves_biweekly"

        read = await client.call_tool("read_dataset", {"slug": first["slug"]})

    assert found.structured_content["source"] == "Source: Bank Negara Malaysia"
    assert '"slug": "international_reserves_biweekly"' in found.content[0].text
    assert not read.is_error
    assert read.structured_content["dataset"]["name"] == first["title"]
    assert read.structured_content["source"] == "Source: Bank Negara Malaysia"


async def test_stdio_explain(server):
    async with Client(server) as client:
        tools = await client.list_tools()
        tool = next(t for t in tools.tools if t.name == "explain_dataset")
        assert tool.annotations.read_only_hint is True
        assert tool.annotations.open_world_hint is True

        result = await client.call_tool("explain_dataset", {"slug": "kijang_emas_daily"})

    assert not result.is_error
    data = result.structured_content
    assert [field["name"] for field in data["fields"]] == ["date", "weight", "selling", "buying"]
    assert data["source"] == "Source: Bank Negara Malaysia"
    assert '"source": "Source: Bank Negara Malaysia"' in result.content[0].text


@pytest.fixture(scope="module")
def github_zip(tmp_path_factory):
    out = tmp_path_factory.mktemp("zip") / "main.zip"
    subprocess.run(
        ["git", "archive", "--format=zip", "--prefix=bnm-open-data-mcp-main/", "-o", str(out), "HEAD"],
        check=True,
        capture_output=True,
    )
    return out


async def test_zip_install(github_zip):
    server = StdioServerParameters(command="uvx", args=["--from", str(github_zip), "bnm-open-data-mcp"])
    async with Client(server) as client:
        tools = await client.list_tools()
        result = await client.call_tool("read_dataset", {"slug": "external_reserves_monthly"})

    assert sorted(t.name for t in tools.tools) == ["explain_dataset", "find_dataset", "read_dataset"]
    assert not result.is_error
    assert result.structured_content["source"] == "Source: Bank Negara Malaysia"


GITHUB_ZIP = "https://github.com/dzaffren/bnm-open-data-mcp/archive/refs/heads/main.zip"


def test_readme_install_command():
    readme = (Path(__file__).parent.parent / "README.md").read_text()
    install = readme.split("## Install\n", 1)[1].split("\n## ", 1)[0]

    assert f"claude mcp add bnm-open-data -- uvx --from {GITHUB_ZIP} bnm-open-data-mcp" in install
    assert f"uv tool install {GITHUB_ZIP}" in install
    assert f"uvx --refresh --from {GITHUB_ZIP} bnm-open-data-mcp" in install
    assert f"uv tool install --reinstall {GITHUB_ZIP}" in install
    assert "uvx bnm-open-data-mcp" not in readme
    assert "uv tool install bnm-open-data-mcp" not in readme

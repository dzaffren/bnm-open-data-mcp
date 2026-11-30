import os
from urllib.parse import quote

import httpx2
import pytest
from mcp import Client
from mcp.client.stdio import StdioServerParameters

pytestmark = [pytest.mark.listing, pytest.mark.anyio]

REGISTRY_URL = "https://registry.modelcontextprotocol.io/v0.1/servers"
NAME = "io.github.dzaffren/bnm-open-data-mcp"
VERSION = os.environ.get("LISTING_VERSION") or "latest"


def registry_entry(name: str, version: str) -> dict:
    url = f"{REGISTRY_URL}/{quote(name, safe='')}/versions"
    response = httpx2.get(f"{url}/{version}", timeout=30)
    if response.status_code == 404:
        if httpx2.get(url, timeout=30).status_code == 404:
            pytest.fail(f"{name} is not in the MCP Registry.")
        pytest.fail(f"The MCP Registry lists {name}, but not version {version}.")
    response.raise_for_status()
    return response.json()["server"]


async def ask_listed(package: dict):
    server = StdioServerParameters(
        command="uvx", args=["--refresh", f"{package['identifier']}=={package['version']}"]
    )
    async with Client(server) as client:
        return await client.call_tool("read_dataset", {"slug": "fx_turnover_daily"})


def test_listed():
    server = registry_entry(NAME, VERSION)

    assert server["title"] == "BNM Open Data (unofficial)"
    if VERSION != "latest":
        assert server["version"] == VERSION
    [package] = server["packages"]
    assert package["registryType"] == "pypi"
    assert package["identifier"] == "bnm-open-data-mcp"
    assert package["version"] == server["version"]
    assert package["transport"] == {"type": "stdio"}


async def test_installs_and_answers():
    package = registry_entry(NAME, VERSION)["packages"][0]

    result = await ask_listed(package)

    assert not result.is_error
    assert result.structured_content["rows"]
    assert result.structured_content["source"] == "Source: Bank Negara Malaysia"

"""The MCP server for data.bnm.gov.my, over stdio."""

import json
import sys
import time
from typing import Annotated, Any

from mcp.server.mcpserver import MCPServer
from mcp.types import CallToolResult, TextContent, ToolAnnotations
from pydantic import Field

from bnm_open_data_mcp import bnm, catalogue, metadata

READ_ONLY = ToolAnnotations(readOnlyHint=True, openWorldHint=True)

Result = Annotated[CallToolResult, dict[str, Any]]

mcp = MCPServer("bnm-open-data-mcp")


def _ok(result: dict[str, Any]) -> CallToolResult:
    return CallToolResult(
        content=[TextContent(type="text", text=json.dumps(result, ensure_ascii=False))],
        structured_content=result,
    )


def _error(error: bnm.BnmError) -> CallToolResult:
    return CallToolResult(content=[TextContent(type="text", text=str(error))], is_error=True)


@mcp.tool(
    description=(
        "Read rows of one Bank Negara Malaysia dataset from data.bnm.gov.my. Give its slug, such as "
        "kijang_emas_daily. To narrow the rows, give start_date and end_date as YYYY, YYYY-MM or YYYY-MM-DD, and "
        'filters as column names and values, such as {"weight": "one_oz"}. Returns up to 1,000 of the newest '
        "matching rows, newest last, with the dataset name, URL, latest data date and counts. When you use these "
        'figures, say "Source: Bank Negara Malaysia". Call explain_dataset to learn what each column means and its unit.'
    ),
    annotations=READ_ONLY,
)
async def read_dataset(
    slug: Annotated[str, Field(description="The dataset slug, such as fx_turnover_daily.")],
    limit: Annotated[
        int, Field(ge=1, description="How many of the newest matching rows to return. Over 1,000 becomes 1,000.")
    ] = bnm.DEFAULT_LIMIT,
    start_date: Annotated[
        str | None, Field(description="The first date to read, inclusive: YYYY, YYYY-MM or YYYY-MM-DD.")
    ] = None,
    end_date: Annotated[
        str | None, Field(description="The last date to read, inclusive: YYYY, YYYY-MM or YYYY-MM-DD.")
    ] = None,
    filters: Annotated[
        dict[str, str | int | float | list[str | int | float]] | None,
        Field(
            description=(
                "Column names and the values to keep. A list keeps any of its values. Every column must match. "
                "Text matches without regard to case."
            )
        ),
    ] = None,
) -> Result:
    start = time.monotonic()
    try:
        result = await bnm.read_dataset(slug, limit, start_date, end_date, filters)
    except bnm.BnmError as e:
        return _error(e)
    print(
        f"read_dataset slug={slug} rows={result['returned_rows']} matched={result['matched_rows']} "
        f"total={result['total_rows']}{' filters=' + ','.join(filters) if filters else ''} "
        f"ms={round((time.monotonic() - start) * 1000)}",
        file=sys.stderr,
    )
    return _ok(result)


@mcp.tool(
    description=(
        "Search the Bank Negara Malaysia data catalogue at data.bnm.gov.my for datasets that match all of your "
        'words, such as "international reserves" or "ringgit exchange rate". Returns up to 50 matches with their '
        "slug, title, description, frequency and dates. Call it with no words to list the 35 sections. Then call "
        "read_dataset with a slug to get the rows. Call explain_dataset for a dataset's columns and method."
    ),
    annotations=READ_ONLY,
)
async def find_dataset(
    query: Annotated[str, Field(description="Words to search for. Leave empty to list the sections.")] = "",
    limit: Annotated[int, Field(ge=1, description="How many matches to return. Over 50 becomes 50.")] = (
        catalogue.DEFAULT_LIMIT
    ),
) -> Result:
    start = time.monotonic()
    try:
        result = await catalogue.find(query, limit)
    except bnm.BnmError as e:
        return _error(e)
    found = f"matches={result['total_matches']}" if "datasets" in result else f"sections={len(result['sections'])}"
    print(
        f"find_dataset query={json.dumps(query, ensure_ascii=False)} {found} "
        f"ms={round((time.monotonic() - start) * 1000)}",
        file=sys.stderr,
    )
    return _ok(result)


@mcp.tool(
    description=(
        "Explain one Bank Negara Malaysia dataset from data.bnm.gov.my: what each column means, its unit and its "
        "codes, how BNM compiles the data, and when it is next updated. Give its slug, such as kijang_emas_daily. "
        "Call it before you read a dataset whose columns or units you don't know."
    ),
    annotations=READ_ONLY,
)
async def explain_dataset(
    slug: Annotated[str, Field(description="The dataset slug, such as kijang_emas_daily.")],
) -> Result:
    start = time.monotonic()
    try:
        result = await metadata.explain(slug)
    except bnm.BnmError as e:
        return _error(e)
    print(
        f"explain_dataset slug={slug} fields={len(result['fields'])} "
        f"bytes={len(json.dumps(result, ensure_ascii=False).encode())} "
        f"ms={round((time.monotonic() - start) * 1000)}",
        file=sys.stderr,
    )
    return _ok(result)


def main() -> None:
    mcp.run()

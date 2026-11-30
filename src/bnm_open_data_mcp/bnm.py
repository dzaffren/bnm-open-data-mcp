"""Read datasets from data.bnm.gov.my."""

import asyncio
import datetime
import html
import io
import math
import re

import httpx2
import pyarrow.compute as pc
import pyarrow.parquet as pq

BASE_URL = "https://data.bnm.gov.my"
TIMEOUT = 30
SOURCE = "Source: Bank Negara Malaysia"
TERMS_URL = f"{BASE_URL}/terms-of-use"
DEFAULT_LIMIT = 100
MAX_LIMIT = 1000

_TITLE = re.compile(r"<title>(.*?)</title>", re.S)
_DESCRIPTION = re.compile(r'<meta name="description" content="([^"]*)"')


def client() -> httpx2.AsyncClient:
    return httpx2.AsyncClient(base_url=BASE_URL, timeout=TIMEOUT, follow_redirects=True)


async def get(http: httpx2.AsyncClient, path: str) -> httpx2.Response:
    return await http.get(path)


def dataset_url(slug: str) -> str:
    return f"{BASE_URL}/data-catalogue/{slug}"


async def read_dataset(slug: str, limit: int = DEFAULT_LIMIT) -> dict:
    async with client() as http:
        page, file = await asyncio.gather(
            get(http, f"/data-catalogue/{slug}"),
            get(http, f"/dataset/{slug}.parquet"),
        )

    parquet = pq.ParquetFile(io.BytesIO(file.content))
    total = parquet.metadata.num_rows
    table = _newest(parquet, min(limit, MAX_LIMIT))
    columns = table.column_names
    rows = [list(row) for row in zip(*(map(_cell, table.column(c).to_pylist()) for c in columns))]
    truncated = total > len(rows)
    note = f"Showing the newest {len(rows):,} of {total:,} rows." if truncated else f"Showing all {total:,} rows."
    if limit > MAX_LIMIT:
        note = f"Asked for {limit:,} rows; the cap is {MAX_LIMIT:,}. {note}"
    latest = "not dated"
    if "date" in parquet.schema_arrow.names:
        dates = parquet.read(columns=["date"]).column("date")
        newest = pc.max(dates).as_py()
        latest = newest.isoformat()
        if pc.all(pc.equal(pc.day(dates), 1)).as_py():
            note += (
                f" Each row is dated the first day of its period, so {latest} is the period"
                f" that starts on {newest.day} {newest:%B} {newest.year}."
            )

    return {
        "dataset": {
            "slug": slug,
            "name": html.unescape(_TITLE.search(page.text).group(1).split(" | ")[0]),
            "description": html.unescape(_DESCRIPTION.search(page.text).group(1)),
            "url": dataset_url(slug),
        },
        "latest_data_date": latest,
        "total_rows": total,
        "returned_rows": len(rows),
        "truncated": truncated,
        "note": note,
        "columns": columns,
        "rows": rows,
        "source": SOURCE,
        "terms_url": TERMS_URL,
    }


def _newest(parquet: pq.ParquetFile, limit: int):
    groups, count = [], 0
    for i in reversed(range(parquet.num_row_groups)):
        groups.insert(0, i)
        count += parquet.metadata.row_group(i).num_rows
        if count >= limit:
            break
    table = parquet.read_row_groups(groups)
    return table.slice(max(table.num_rows - limit, 0))


def _cell(value):
    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()
    if isinstance(value, float) and math.isnan(value):
        return None
    return value

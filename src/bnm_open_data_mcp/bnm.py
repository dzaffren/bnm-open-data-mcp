"""Read datasets from data.bnm.gov.my."""

import asyncio
import calendar
import datetime
import functools
import html
import io
import math
import re

import httpx2
import pyarrow as pa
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


_SLUG = re.compile(r"[a-z0-9_]+")


class BnmError(Exception):
    """A failure the caller should read as one line of text."""


class DatasetNotFound(BnmError):
    def __init__(self, slug: str):
        super().__init__(f"No dataset named {slug} on data.bnm.gov.my.")


class SiteDown(BnmError):
    def __init__(self):
        super().__init__("data.bnm.gov.my did not answer.")


class BadInput(BnmError):
    """A date or a filter the read can't use."""


def check_slug(slug: str) -> None:
    if not _SLUG.fullmatch(slug):
        raise DatasetNotFound(slug)


async def get(http: httpx2.AsyncClient, path: str) -> httpx2.Response:
    try:
        response = await http.get(path)
    except httpx2.TransportError as e:
        raise SiteDown() from e
    if response.status_code >= 500:
        raise SiteDown()
    return response


def dataset_url(slug: str) -> str:
    return f"{BASE_URL}/data-catalogue/{slug}"


_PERIOD = re.compile(r"^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?$")


def parse_period(text: str, side: str) -> datetime.date:
    error = BadInput(f"{side}_date must be YYYY, YYYY-MM or YYYY-MM-DD.")
    found = _PERIOD.match(text)
    if not found:
        raise error
    year, month, day = (int(part) if part else None for part in found.groups())
    try:
        if side == "start":
            return datetime.date(year, 1 if month is None else month, 1 if day is None else day)
        month = 12 if month is None else month
        return datetime.date(year, month, calendar.monthrange(year, month)[1] if day is None else day)
    except ValueError as e:
        raise error from e


async def read_dataset(
    slug: str,
    limit: int = DEFAULT_LIMIT,
    start_date: str | None = None,
    end_date: str | None = None,
    filters: dict | None = None,
) -> dict:
    check_slug(slug)
    start = parse_period(start_date, "start") if start_date else None
    end = parse_period(end_date, "end") if end_date else None
    if start and end and start > end:
        raise BadInput(f"start_date {start_date} is after end_date {end_date}.")
    async with client() as http:
        responses = await asyncio.gather(
            get(http, f"/data-catalogue/{slug}"),
            get(http, f"/dataset/{slug}.parquet"),
            return_exceptions=True,
        )
    for response in responses:
        if isinstance(response, Exception):
            raise response
    page, file = responses
    if page.status_code == 404 or file.status_code == 404:
        raise DatasetNotFound(slug)

    parquet = pq.ParquetFile(io.BytesIO(file.content))
    names = parquet.schema_arrow.names
    if (start or end) and "date" not in names:
        raise BadInput(f"{slug} has no date column, so it can't be filtered by date.")
    for name in filters or {}:
        if name not in names:
            raise BadInput(f"{slug} has no column named {name}. Its columns are {', '.join(names)}.")
    total = parquet.metadata.num_rows
    narrowed = bool(start or end or filters)
    if narrowed:
        table, matched, why = select_rows(parquet, min(limit, MAX_LIMIT), start, end, filters or {})
    else:
        table, matched, why = _newest(parquet, min(limit, MAX_LIMIT)), total, []
    columns = table.column_names
    rows = [list(row) for row in zip(*(map(_cell, table.column(c).to_pylist()) for c in columns))]
    truncated = matched > len(rows)
    if why:
        note = " ".join(why)
    elif narrowed:
        shown = f"the newest {len(rows):,}" if truncated else f"all {matched:,}"
        note = f"{matched:,} rows match the filters. Showing {shown}."
    elif truncated:
        note = f"Showing the newest {len(rows):,} of {total:,} rows."
    else:
        note = f"Showing all {total:,} rows."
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

    result = {
        "dataset": {
            "slug": slug,
            "name": html.unescape(_TITLE.search(page.text).group(1).split(" | ")[0]),
            "description": html.unescape(_DESCRIPTION.search(page.text).group(1)),
            "url": dataset_url(slug),
        },
        "latest_data_date": latest,
        "total_rows": total,
        "matched_rows": matched,
        "returned_rows": len(rows),
        "truncated": truncated,
        "range": {"start": start and start.isoformat(), "end": end and end.isoformat()},
    }
    if filters:
        result["filters"] = filters
    return result | {
        "note": note,
        "columns": columns,
        "rows": rows,
        "source": SOURCE,
        "terms_url": TERMS_URL,
    }


def select_rows(parquet: pq.ParquetFile, limit: int, start, end, filters: dict):
    found = parquet.read(columns=list(dict.fromkeys((["date"] if start or end else []) + list(filters))))
    masks, why = [], []
    for name, wanted in filters.items():
        values = wanted if isinstance(wanted, list) else [wanted]
        mask = _matching(found.column(name), values)
        if not pc.any(mask).as_py():
            why.append(_miss_note(name, values, found.column(name)))
        masks.append(mask)
    if start or end:
        dates = found.column("date")
        in_range = pc.and_(
            pc.greater_equal(dates, start or datetime.date.min), pc.less_equal(dates, end or datetime.date.max)
        )
        if not pc.any(in_range).as_py():
            span = f"from {start} to {end}" if start and end else f"from {start} on" if start else f"up to {end}"
            why.append(f"No rows {span}. The dataset runs from {pc.min(dates).as_py()} to {pc.max(dates).as_py()}.")
        masks.append(in_range)
    matches = pc.indices_nonzero(functools.reduce(pc.and_, masks)).to_pylist()
    taken = matches[max(len(matches) - limit, 0) :]
    if not taken:
        return parquet.schema_arrow.empty_table(), len(matches), why
    groups, offset, first_offset = [], 0, None
    for i in range(parquet.num_row_groups):
        size = parquet.metadata.row_group(i).num_rows
        if offset + size > taken[0] and offset <= taken[-1]:
            groups.append(i)
            first_offset = offset if first_offset is None else first_offset
        offset += size
    table = parquet.read_row_groups(groups)
    return table.take([i - first_offset for i in taken]), len(matches), why


def _matching(column, values: list):
    if pa.types.is_string(column.type) or pa.types.is_large_string(column.type):
        return pc.is_in(pc.utf8_lower(column), value_set=pa.array([str(value).lower() for value in values], column.type))
    wanted = []
    for value in values:
        try:
            wanted.append(pa.array([value]).cast(column.type))
        except (pa.ArrowException, OverflowError):
            pass
    return pc.is_in(column, value_set=pa.concat_arrays(wanted) if wanted else pa.array([], column.type))


def _miss_note(name: str, values: list, column) -> str:
    held = [str(_cell(value)) for value in pc.drop_null(pc.unique(column)).to_pylist()]
    note = f"No row has {name} {' or '.join(map(str, values))}."
    if len(held) <= 50:
        return f"{note} {name} has these values: {', '.join(held)}."
    return f"{note} {name} has {len(held):,} values. Read without this filter to see some."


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

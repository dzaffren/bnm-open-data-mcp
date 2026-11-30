"""Search the data.bnm.gov.my data catalogue."""

import re
from html.parser import HTMLParser

from bnm_open_data_mcp import bnm

DEFAULT_LIMIT = 10
MAX_LIMIT = 50

_WORD = re.compile(r"[^\W_]+")


class _Rows(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []

    def handle_starttag(self, tag, attrs):
        row = dict(attrs)
        if row.get("data-id"):
            self.rows.append(row)


async def load() -> list[dict]:
    async with bnm.client() as http:
        response = await bnm.get(http, "/data-catalogue")
    parser = _Rows()
    parser.feed(response.text)
    return parser.rows


async def find(query: str, limit: int = DEFAULT_LIMIT) -> dict:
    rows = await load()
    words = _words(query)
    ranked = []
    for row in rows:
        text = _words(" ".join(row[k] for k in ("data-id", "data-title", "data-desc", "data-section")))
        if all(_starts(word, text) for word in words):
            title = _words(row["data-title"])
            ranked.append((-sum(_starts(word, title) for word in words), row))
    ranked.sort(key=lambda hit: hit[0])
    shown = min(limit, MAX_LIMIT)
    matches = [_match(row) for _, row in ranked[:shown]]
    total = len(ranked)
    truncated = total > len(matches)
    note = f"{total} datasets match."
    if truncated:
        note = f"Showing {len(matches)} of {total} matches."
        if shown < MAX_LIMIT:
            note += f" Ask for up to {MAX_LIMIT} with limit."
    if limit > MAX_LIMIT:
        note = f"Asked for {limit:,} matches; the cap is {MAX_LIMIT}. {note}"
    return {
        "query": query,
        "total_matches": total,
        "returned": len(matches),
        "truncated": truncated,
        "note": note,
        "datasets": matches,
        "source": bnm.SOURCE,
        "terms_url": bnm.TERMS_URL,
    }


def _words(text: str) -> list[str]:
    return _WORD.findall(text.lower())


def _starts(word: str, words: list[str]) -> bool:
    return any(w.startswith(word) for w in words)


def _match(row: dict) -> dict:
    return {
        "slug": row["data-id"],
        "title": row["data-title"],
        "description": row["data-desc"],
        "frequency": row["data-freq"],
        "first_date": row["data-start"] or "not dated",
        "latest_date": row["data-key"] or "not dated",
        "url": bnm.dataset_url(row["data-id"]),
    }

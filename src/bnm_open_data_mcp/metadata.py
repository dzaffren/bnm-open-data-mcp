"""Explain a dataset from the metadata on its data.bnm.gov.my page."""

import json
from html.parser import HTMLParser

from bnm_open_data_mcp import bnm

_FIELD_KEYS = ("name", "type", "title", "description")
_CITE_KEYS = ("author", "title", "year", "url")
_PENDING = "BNM has not published the methodology for this dataset yet."


class MetadataUnreadable(bnm.BnmError):
    def __init__(self, slug: str):
        super().__init__(f"Could not read the metadata for {slug}.")


async def explain(slug: str) -> dict:
    bnm.check_slug(slug)
    async with bnm.client() as http:
        page = await bnm.get(http, f"/data-catalogue/{slug}")
    if page.status_code == 404:
        raise bnm.DatasetNotFound(slug)
    try:
        return _result(slug, decode_props(find_island(page.text))["data"])
    except (ValueError, TypeError, KeyError, AttributeError) as e:
        raise MetadataUnreadable(slug) from e


def _result(slug: str, data: dict) -> dict:
    discontinued = data["status"] == "discontinued"
    notes = []
    if discontinued:
        notes.append(f"BNM no longer updates this dataset. Its last observation is {data['last_obs']}.")
    if data["methodology_pending"]:
        notes.append(_PENDING)

    return {
        "dataset": {
            "slug": slug,
            "name": data["title"],
            "description": data["description"],
            "url": bnm.dataset_url(slug),
        },
        "frequency": data["frequency"].lower(),
        "status": data["status"],
        "first_observation": data["first_obs"],
        "last_observation": data["last_obs"],
        "last_updated": data["last_updated"],
        "next_update": None if discontinued else data["next_update"],
        "fields": [_field(field) for field in data["fields"]],
        "methodology": data["methodology"],
        "notes": data["notes"],
        "definitions": data["definitions"],
        "citation": {key: data["cite"][key] for key in _CITE_KEYS},
        "note": " ".join(notes) or None,
        "source": bnm.SOURCE,
        "terms_url": bnm.TERMS_URL,
    }


def _field(field: dict) -> dict:
    result = {key: field[key] for key in _FIELD_KEYS}
    if "values" in field:
        result["values"] = field["values"]
    return result


class _IslandFinder(HTMLParser):
    def __init__(self):
        super().__init__()
        self.props = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "astro-island" and "DataCatalogueShow" in (attrs.get("component-url") or ""):
            self.props = attrs.get("props")


def find_island(page: str) -> str | None:
    finder = _IslandFinder()
    finder.feed(page)
    return finder.props


def decode_props(props: str) -> dict:
    return {key: _unwrap(value) for key, value in json.loads(props).items()}


def _unwrap(value):
    kind, inner = value
    if kind == 0:
        return {key: _unwrap(item) for key, item in inner.items()} if isinstance(inner, dict) else inner
    if kind == 1:
        return [_unwrap(item) for item in inner]
    raise ValueError(f"Unknown Astro wrapper {kind}.")

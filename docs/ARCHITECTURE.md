# BNMOpenDataMCP · architecture

**Status:** Active · **Updated:** 2026-11-30 by /ship explain-dataset

## Context

```mermaid
flowchart LR
    C[LLM client, such as Claude Code] -- "stdio: tools/call" --> P[bnm-open-data-mcp]
    P -- "GET page and Parquet file" --> W[data.bnm.gov.my]
```

## Components

```mermaid
flowchart LR
    S[server.py] -- "slug, limit, dates, filters" --> B[bnm.py]
    S -- "query, limit" --> K[catalogue.py]
    K -- "GET through the bnm.py helper" --> B
    S -- "slug" --> M[metadata.py]
    M -- "GET through the bnm.py helper" --> B
    M -- "fields, methodology, status, citation" --> S
    B -- "GET /data-catalogue and /dataset/slug.parquet" --> W[data.bnm.gov.my]
    B -- "rows, name, latest date, source" --> S
    K -- "matches or sections" --> S
```

| Component | Folder | What it does |
| --------- | ------ | ------------ |
| `server.py` | `src/bnm_open_data_mcp/` | The MCP server. It declares the tools and turns a `BnmError` into an `is_error` result with one line of text. |
| `bnm.py` | `src/bnm_open_data_mcp/` | Gets a dataset page and its Parquet file at the same time, and reads the newest rows, or the newest rows in a date range that match column filters, with the source line. |
| `catalogue.py` | `src/bnm_open_data_mcp/` | Reads the 215 rows of the catalogue page from their `data-*` attributes, and searches them by word starts. |
| `metadata.py` | `src/bnm_open_data_mcp/` | Reads the `DataCatalogueShow` props on a dataset page, and returns each field's meaning, unit and codes, with BNM's methodology, status and citation. |
| `full-catalogue.yml` | `.github/workflows/` | Each Monday, reads and explains every catalogue dataset, so a broken one shows within 7 days. |

### Release

```mermaid
flowchart LR
    T[tag v*] -- "check_versions.py" --> P[publish.yml: PyPI]
    P -- "calls" --> R[registry-publish.yml]
    R -- "server.json, OIDC" --> MR[MCP Registry]
    R -- "calls with the version" --> L[listing-check.yml]
    L -- "uvx bnm-open-data-mcp==version" --> MR
```

| Component | Folder | What it does |
| --------- | ------ | ------------ |
| `server.json` | repo root | The MCP Registry entry: name, title, description and the PyPI package. |
| `check_versions.py` | `scripts/` | Stops a release before any upload when the tag, `pyproject.toml` and `server.json` disagree. |
| `registry-publish.yml` | `.github/workflows/` | Waits for PyPI, checks the `mcp-publisher` signature, and publishes `server.json` with GitHub OIDC. |
| `listing-check.yml` | `.github/workflows/` | After each release and each Monday, reads the registry entry and starts the package it names. |

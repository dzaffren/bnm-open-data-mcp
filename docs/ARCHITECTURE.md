# BNMOpenDataMCP · architecture

**Status:** Active · **Updated:** 2026-11-30 by /ship find-dataset

## Context

```mermaid
flowchart LR
    C[LLM client, such as Claude Code] -- "stdio: tools/call" --> P[bnm-open-data-mcp]
    P -- "GET page and Parquet file" --> W[data.bnm.gov.my]
```

## Components

```mermaid
flowchart LR
    S[server.py] -- "slug, limit" --> B[bnm.py]
    S -- "query, limit" --> K[catalogue.py]
    K -- "GET through the bnm.py helper" --> B
    B -- "GET /data-catalogue and /dataset/slug.parquet" --> W[data.bnm.gov.my]
    B -- "rows, name, latest date, source" --> S
    K -- "matches or sections" --> S
```

| Component | Folder | What it does |
| --------- | ------ | ------------ |
| `server.py` | `src/bnm_open_data_mcp/` | The MCP server. It declares the tools and turns a `BnmError` into an `is_error` result with one line of text. |
| `bnm.py` | `src/bnm_open_data_mcp/` | Gets a dataset page and its Parquet file at the same time, and reads the newest rows with the source line. |
| `catalogue.py` | `src/bnm_open_data_mcp/` | Reads the 215 rows of the catalogue page from their `data-*` attributes, and searches them by word starts. |
| `full-catalogue.yml` | `.github/workflows/` | Each Monday, reads every catalogue dataset, so a broken one shows within 7 days. |
